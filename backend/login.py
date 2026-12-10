"""
Session auth (Flask-Login). Frontend contract: frontend/src/login/state/api.js

  POST /api/auth/register  { username, password, store_name } -> 201 { user }  (also logs in)
  POST /api/auth/login     { username, password }             -> 200 { user }
  GET  /api/auth/me                                           -> 200 { user } | 401
  POST /api/auth/logout                                       -> 204

user = { id, username, store_name }. Errors are JSON { error }.
app.py calls login_manager.init_app(app) and registers auth_bp.
"""
from flask import Blueprint, jsonify, request
from flask_login import LoginManager, current_user, login_required, login_user, logout_user
from sqlalchemy.exc import IntegrityError

from models import User, db

login_manager = LoginManager()
auth_bp = Blueprint("auth", __name__)


@login_manager.user_loader
def load_user(user_id):
    """Runs on every request: turns the id stored in the session cookie back into a User."""
    return db.session.get(User, int(user_id))


@login_manager.unauthorized_handler
def unauthorized():
    """@login_required with no session -> JSON 401 (the default redirects to a login page)."""
    return jsonify({"error": "Not logged in."}), 401


def user_json(user):
    return {"id": user.id, "username": user.username, "store_name": user.store_name}


@auth_bp.route("/api/auth/register", methods=["POST"])
def register():
    body = request.get_json(silent=True) or {}
    username = (body.get("username") or "").strip()
    password = body.get("password") or ""  # passwords aren't trimmed
    store_name = (body.get("store_name") or "").strip()
    if not (username and password and store_name):
        return jsonify({"error": "Username, password, and store name are required."}), 400
    if User.query.filter_by(username=username).first():
        return jsonify({"error": "That username is taken."}), 409

    user = User(username=username, store_name=store_name)
    user.set_password(password)
    db.session.add(user)
    try:
        db.session.commit()
    except IntegrityError:  # two sign-ups raced for the same username
        db.session.rollback()
        return jsonify({"error": "That username is taken."}), 409

    login_user(user)
    return jsonify({"user": user_json(user)}), 201


@auth_bp.route("/api/auth/login", methods=["POST"])
def login():
    body = request.get_json(silent=True) or {}
    username = (body.get("username") or "").strip()
    password = body.get("password") or ""
    if not (username and password):
        return jsonify({"error": "Username and password are required."}), 400

    user = User.query.filter_by(username=username).first()
    if user is None or not user.check_password(password):
        # same message either way, so nobody can probe which usernames exist
        return jsonify({"error": "Wrong username or password."}), 401

    login_user(user)
    return jsonify({"user": user_json(user)})


@auth_bp.route("/api/auth/me")
@login_required
def me():
    return jsonify({"user": user_json(current_user)})


@auth_bp.route("/api/auth/logout", methods=["POST"])
def logout():
    logout_user()
    return "", 204
