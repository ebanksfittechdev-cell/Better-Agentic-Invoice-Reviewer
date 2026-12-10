from flask import abort, make_response
from flask_login import current_user

from login import login_manager


def money(value):
    """Decimal -> '22.00' string (avoids float rounding in JSON)."""
    return None if value is None else f"{value:.2f}"


def iso(value):
    return value.isoformat() if value else None


def current_store():
    """The logged-in store (whoever this request's session cookie belongs to).

    Every data route calls this first and filters by store.id, so this one check protects them all.
    Nobody logged in -> stop the request with the same JSON 401 as /api/auth/me.
    """
    if not current_user.is_authenticated:
        # unauthorized() returns login.py's (json, 401) tuple; abort() needs a single Response
        abort(make_response(login_manager.unauthorized()))  # {"error": "Not logged in."}, 401
    return current_user._get_current_object()  # the real User row, not Flask-Login's proxy
