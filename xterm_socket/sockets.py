import logging

from .auth import is_authorized
from .terminal import NAMESPACE


def register_events(socketio, session):
    @socketio.on("connect", namespace=NAMESPACE)
    def on_connect(_auth=None):
        if not is_authorized():
            return False  # reject the connection
        logging.info("client connected")
        session.ensure_started()

    @socketio.on("pty-input", namespace=NAMESPACE)
    def on_input(data):
        text = data.get("input") if isinstance(data, dict) else None
        if isinstance(text, str):
            session.write(text)

    @socketio.on("resize", namespace=NAMESPACE)
    def on_resize(data):
        try:
            session.resize(int(data["rows"]), int(data["cols"]))
        except (KeyError, TypeError, ValueError):
            logging.debug("ignored invalid resize payload: %r", data)
