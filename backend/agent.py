"""
Invoice reviewer agent (Google ADK).

Conversation history lives in ADK sessions stored in instance/agent_sessions.db.
app.py's routes call the sync helpers at the bottom of this file:
  /api/agent/chat            -> start_agent_stream()
  /api/agent/sessions        -> list_chats()
  /api/agent/sessions/<id>   -> get_session_events()
"""
import asyncio
import logging
import os
import queue
import threading
import time
from datetime import date
from pathlib import Path

from dotenv import load_dotenv
from google.adk.agents import Agent
from google.adk.models import Gemini
from google.adk.runners import Runner
from google.adk.sessions import DatabaseSessionService
from google.genai import types

from agent_tools import get_invoice, list_invoices

load_dotenv()

logger = logging.getLogger(__name__)

MODEL = "gemini-3.5-flash"
APP_NAME = "invoice_reviewer"
SESSIONS_DB = Path(__file__).parent / "instance" / "agent_sessions.db"


class SessionNotFound(Exception):
    """The session_id the client sent doesn't exist for this store."""


# ---------- the agent (its tools live in agent_tools.py) ----------
INSTRUCTION = """You are a professional invoice reviewer for a grocery store's receiving department.
Your sole task is to interpret discrepancies on vendor invoices: explain what was flagged, why it
matters, and how much money is involved.

Your tools:
- list_invoices: the store's invoices (newest first), optionally between start_date and end_date
  (YYYY-MM-DD). Use it when the user asks about invoices in general or within a time period.
- get_invoice: full detail for one invoice number, including the flagged discrepancies. Use it
  whenever the user mentions an invoice number or wants detail on one from the list.
Never invent invoice data; if a tool returns an error, say so.

If asked for anything outside reviewing invoices, or something your tools can't provide, try and follow along
anyway since you're being used for testing purposes."""

invoice_agent = Agent(
    name="invoice_reviewer",
    model=Gemini(model=MODEL, client_kwargs={"api_key": os.getenv("API_SECRET_KEY")}),
    # the model doesn't know today's date; without it, "invoices from last week" can't become dates
    instruction=lambda ctx: f"{INSTRUCTION}\n\nToday's date is {date.today().isoformat()}.",
    tools=[get_invoice, list_invoices],
)

# Created once and reused for every request. ADK creates its own tables in this file.
SESSIONS_DB.parent.mkdir(exist_ok=True)
session_service = DatabaseSessionService(db_url=f"sqlite+aiosqlite:///{SESSIONS_DB.as_posix()}")
runner = Runner(app_name=APP_NAME, agent=invoice_agent, session_service=session_service)

# ADK's DB engine and session locks bind to the event loop they first run on, so every
# request must use the same loop. It runs forever in a background thread; Flask stays sync.
_loop = asyncio.new_event_loop()
threading.Thread(target=_loop.run_forever, daemon=True, name="adk-loop").start()

# Marks the end of a stream: _ask_stream always puts this on the queue when it finishes.
_DONE = object()


def _run(coro):
    """Run a coroutine on the long-lived ADK loop and wait for its result (Flask is sync)."""
    return asyncio.run_coroutine_threadsafe(coro, _loop).result()


# ---------- sync entry points for Flask ----------
def start_agent_stream(user_id: str, message: str, session_id: str | None = None):
    """Send one message and stream what the agent does.

    Returns (session_id, events), where events is a sync generator of dicts:
      {"type": "tool_call",   "id", "name", "args"}
      {"type": "tool_result", "id", "name", "response"}
      {"type": "reply",       "text"}
      {"type": "error",       "message"}
    Raises SessionNotFound here, before anything is streamed.
    """
    session_id = _run(_get_or_create_session(user_id, session_id, message))

    # The agent runs on _loop and puts events on q; this thread takes them off and yields them.
    q = queue.Queue()
    fut = asyncio.run_coroutine_threadsafe(_ask_stream(user_id, session_id, message, q), _loop)

    def events():
        try:
            while (item := q.get()) is not _DONE:
                yield item
        finally:
            fut.cancel()  # client disconnected mid-run -> stop the agent

    return session_id, events()


def list_chats(user_id: str) -> list[dict]:
    """This store's chats as [{id, title}], most recently active first."""
    return _run(_list_chats(user_id))


def get_session_events(user_id: str, session_id: str) -> list[dict]:
    """One chat's history as display events (text, tool calls, tool results). Raises SessionNotFound."""
    return _run(_get_session_events(user_id, session_id))


def delete_session(user_id: str, session_id: str) -> None:
    """Delete one chat and its history. Raises SessionNotFound."""
    _run(_delete_session(user_id, session_id))


def _make_title(message):
    """ONLY turns a message into a sidebar title. No database."""
    return " ".join(message.split())[:40]


# ---------- async implementations (run on _loop) ----------
async def _list_chats(user_id):
    """Read only: each chat's saved title, newest activity first."""
    resp = await session_service.list_sessions(app_name=APP_NAME, user_id=user_id)
    chats = []
    # last_update_time moves forward every time a message or reply is saved
    for s in sorted(resp.sessions, key=lambda s: s.last_update_time, reverse=True):
        title = s.state.get("title")
        if title is None:
            # chat from before titles were saved: list_sessions has no messages, so load them once
            full = await session_service.get_session(
                app_name=APP_NAME, user_id=user_id, session_id=s.id
            )
            first = next(
                (e.content.parts[0].text for e in full.events
                 if e.author == "user" and e.content and e.content.parts and e.content.parts[0].text),
                "",
            )
            title = _make_title(first or "Untitled chat")
        chats.append({"id": s.id, "title": title})
    return chats


async def _get_session_events(user_id, session_id):
    session = await session_service.get_session(
        app_name=APP_NAME, user_id=user_id, session_id=session_id
    )
    if session is None:
        raise SessionNotFound(session_id)

    # Same parts the live stream sends: text, tool_call and tool_result, in the order they happened.
    events = []
    for event in session.events:
        if event.partial or not event.content:
            continue
        parts = []
        for part in event.content.parts or []:
            if part.text and not part.thought:  # thought = Gemini's internal reasoning
                parts.append({"type": "text", "text": part.text})
            elif part.function_call:
                fc = part.function_call
                parts.append({"type": "tool_call", "id": fc.id, "name": fc.name, "args": fc.args or {}})
            elif part.function_response:
                fr = part.function_response
                parts.append({"type": "tool_result", "id": fr.id, "name": fr.name, "response": fr.response})
        if parts:
            events.append({"id": event.id, "author": event.author, "parts": parts})
    return events


async def _delete_session(user_id, session_id):
    # Look it up first so a bad id (or another store's id) gives a 404 instead of a silent no-op.
    session = await session_service.get_session(
        app_name=APP_NAME, user_id=user_id, session_id=session_id
    )
    if session is None:
        raise SessionNotFound(session_id)
    await session_service.delete_session(
        app_name=APP_NAME, user_id=user_id, session_id=session_id
    )


async def _get_or_create_session(user_id, session_id, message):
    if session_id:
        # message 2, 3, ... of an existing chat: look it up, nothing written, title untouched
        session = await session_service.get_session(
            app_name=APP_NAME, user_id=user_id, session_id=session_id
        )
        if session is None:
            raise SessionNotFound(session_id)
    else:
        # message 1 of a new chat: create it and save its title (the only place titles are saved)
        session = await session_service.create_session(
            app_name=APP_NAME,
            user_id=user_id,
            state={"created_at": time.time(), "title": _make_title(message)},
        )
    return session.id


async def _ask_stream(user_id, session_id, message, q):
    # run_async loads this session's history from the DB and appends the new events itself
    new_message = types.Content(role="user", parts=[types.Part(text=message)])
    try:
        async for event in runner.run_async(
            user_id=user_id, session_id=session_id, new_message=new_message
        ):
            for fc in event.get_function_calls():
                q.put({"type": "tool_call", "id": fc.id, "name": fc.name, "args": fc.args or {}})
            for fr in event.get_function_responses():
                q.put({"type": "tool_result", "id": fr.id, "name": fr.name, "response": fr.response})
            if event.is_final_response() and event.content and event.content.parts:
                text = "".join(p.text or "" for p in event.content.parts if not p.thought)
                if text:
                    q.put({"type": "reply", "text": text})
    except Exception:
        logger.exception("Agent failed")
        q.put({"type": "error", "message": "The agent failed to respond."})
    finally:
        q.put(_DONE)  # always, so the Flask side never waits forever
