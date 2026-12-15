import hmac
import logging

from flask import Response, current_app, request

OPEN_ENDPOINTS = {"ping"}  # reachable without credentials (health checks)


def _same(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode(), b.encode())


def is_authorized() -> bool:
    """True if auth is disabled or the request carries valid Basic credentials."""
    password = current_app.config.get("AUTH_PASSWORD")
    if not password:
        return True
    auth = request.authorization
    if auth is None:
        return False
    user_ok = _same(auth.username or "", current_app.config["AUTH_USER"])
    pass_ok = _same(auth.password or "", password)
    return user_ok and pass_ok


def init_auth(app, user: str, password: str | None):
    app.config.update(AUTH_USER=user, AUTH_PASSWORD=password)
    if not password:
        logging.warning("TERMINAL_PASSWORD is not set: anyone who can reach this server gets a shell!")

    @app.before_request
    def require_auth():
        if request.endpoint in OPEN_ENDPOINTS or is_authorized():
            return None
        return Response("Authentication required", 401, {"WWW-Authenticate": 'Basic realm="Terminal"'})
