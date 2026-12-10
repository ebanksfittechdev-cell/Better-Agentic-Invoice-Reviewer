import json
import os

from dotenv import load_dotenv
from flask import Flask, Response, jsonify, request
from flask_cors import CORS

from agent import (
    SessionNotFound,
    delete_session,
    get_session_events,
    list_chats,
    start_agent_stream,
)
from agent_tools import init_tools
from helper import current_store
from login import auth_bp, login_manager
from models import db
from vendor_routes import vendor_bp
from invoice_routes import invoice_bp

load_dotenv()

app = Flask(__name__)

# Signs the Flask-Login session cookie. Fails loudly at startup if it's missing from .env.
app.config["SECRET_KEY"] = os.environ["FLASK_SECRET_KEY"]
# Never send the session cookie on requests another website starts (blocks CSRF). Browsers mostly
# default to this already; set explicitly so it doesn't depend on the browser.
app.config["SESSION_COOKIE_SAMESITE"] = "Lax"

# Database config (SQLite file lives in backend/instance/app.db)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///app.db"
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

# Flask refuses bigger request bodies with 413 before reading them. Uploads are capped at 2 MB
# in invoice_routes.py; the extra room here is for the multipart wrapping around the file.
app.config["MAX_CONTENT_LENGTH"] = 3 * 1024 * 1024

db.init_app(app)

# Allow the Vite dev server to call the API
CORS(app, origins=["http://localhost:5173"])

login_manager.init_app(app)

app.register_blueprint(auth_bp)
app.register_blueprint(vendor_bp)
app.register_blueprint(invoice_bp)

init_tools(app)  # the agent's tools query the Flask DB


@app.errorhandler(413)
def too_large(_error):
    # Flask's default 413 is an HTML page; the frontend expects JSON { error }
    return jsonify({"error": "That file is over 2 MB."}), 413


@app.route("/api/health")
def health():
    return jsonify({"status": "ok"})


def _sse(data: dict) -> str:
    """One Server-Sent Events message."""
    return f"data: {json.dumps(data, default=str)}\n\n"


@app.route("/api/agent/chat", methods=["POST"])
def agent_chat():
    """Body: { message, session_id? }. History lives in the agent's DB session, not the request.

    Streams SSE events: session, tool_call, tool_result, reply, error.
    """
    store = current_store()
    body = request.get_json(silent=True) or {}
    message = (body.get("message") or "").strip()
    if not message:
        return jsonify({"error": "Message is required."}), 400

    try:
        session_id, events = start_agent_stream(str(store.id), message, body.get("session_id"))
    except SessionNotFound:
        return jsonify({"error": "Session not found."}), 404
    except Exception:
        app.logger.exception("Agent failed to start")
        return jsonify({"error": "The agent failed to respond."}), 502

    def stream():
        try:
            yield _sse({"type": "session", "session_id": session_id})
            for event in events:
                yield _sse(event)
        finally:
            events.close()  # client disconnected -> cancel the agent run

    return Response(
        stream(),
        mimetype="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@app.route("/api/agent/sessions")
def agent_sessions():
    """This store's chats as [{id, title}], most recently active first."""
    store = current_store()
    return jsonify({"chats": list_chats(str(store.id))})


@app.route("/api/agent/sessions/<session_id>")
def agent_session(session_id):
    """One chat's history: user messages, tool calls and results, and agent replies."""
    store = current_store()
    try:
        events = get_session_events(str(store.id), session_id)
    except SessionNotFound:
        return jsonify({"error": "Session not found."}), 404
    return jsonify({"session_id": session_id, "events": events})


@app.route("/api/agent/sessions/<session_id>", methods=["DELETE"])
def delete_agent_session(session_id):
    """Delete one chat and its history."""
    store = current_store()
    try:
        delete_session(str(store.id), session_id)
    except SessionNotFound:
        return jsonify({"error": "Session not found."}), 404
    return "", 204


with app.app_context():
    db.create_all()


if __name__ == "__main__":
    # "stat" reloader compares file modification times only. The default watchdog reloader on
    # Windows treats file *reads* (last-access updates) inside backend/env as changes and
    # restarts the server mid-request.
    app.run(debug=True, port=5000, reloader_type="stat")
