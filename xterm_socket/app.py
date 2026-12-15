#!/usr/bin/env python3
import argparse
import logging
import os
import secrets
import shlex
import sys

from flask import Flask, render_template
from flask_socketio import SocketIO

from . import __version__
from .auth import init_auth
from .files import files_bp
from .sockets import register_events
from .terminal import PtySession

MAX_UPLOAD_BYTES = 16 * 1024 * 1024

socketio = SocketIO(async_mode="threading")


def create_app(command: list[str], upload_dir: str = "uploads") -> Flask:
    app = Flask(__name__)
    app.config.update(
        SECRET_KEY=os.getenv("SECRET_KEY") or secrets.token_hex(32),
        UPLOAD_FOLDER=os.path.abspath(upload_dir),
        MAX_CONTENT_LENGTH=MAX_UPLOAD_BYTES,
    )
    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)

    init_auth(app, os.getenv("TERMINAL_USER", "admin"), os.getenv("TERMINAL_PASSWORD"))
    app.register_blueprint(files_bp)
    app.add_url_rule("/", "index", lambda: render_template("index.html"))
    app.add_url_rule("/ping", "ping", lambda: "1")

    socketio.init_app(app)
    register_events(socketio, PtySession(socketio, command))
    return app


def parse_args():
    parser = argparse.ArgumentParser(
        description="A fully functional terminal in your browser.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("-p", "--port", default=int(os.getenv("PORT") or 4000), type=int, help="port to run server on")
    parser.add_argument("--host", default="0.0.0.0", help="host to bind (0.0.0.0 allows access from other hosts)")
    parser.add_argument("--debug", action="store_true", help="debug the server")
    parser.add_argument("--version", action="store_true", help="print version and exit")
    parser.add_argument("--command", default="bash", help="command to run in the terminal")
    parser.add_argument("--upload-dir", default=os.getenv("UPLOAD_DIR") or "uploads", help="folder for uploaded/downloadable files")
    parser.add_argument("--cmd-args", default="", help="arguments for the command, e.g. --cmd-args='arg1 arg2 --flag'")
    return parser.parse_args()


def main():
    args = parse_args()
    if args.version:
        print(__version__)
        return 0

    logging.basicConfig(
        format="\033[92mxterm-socket > \033[0m%(levelname)s (%(funcName)s:%(lineno)s) %(message)s",
        stream=sys.stdout,
        level=logging.DEBUG if args.debug else logging.INFO,
    )
    logging.getLogger("werkzeug").setLevel(logging.ERROR)

    app = create_app([args.command, *shlex.split(args.cmd_args)], args.upload_dir)
    logging.info("serving on http://%s:%s", args.host, args.port)
    socketio.run(app, host=args.host, port=args.port, debug=args.debug, allow_unsafe_werkzeug=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
