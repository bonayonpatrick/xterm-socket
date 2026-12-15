import os

from flask import Blueprint, abort, current_app, redirect, render_template, request, send_from_directory, url_for
from werkzeug.utils import secure_filename

files_bp = Blueprint("files", __name__)


def _upload_dir() -> str:
    return current_app.config["UPLOAD_FOLDER"]


@files_bp.get("/upload")
def upload_page():
    with os.scandir(_upload_dir()) as entries:
        files = sorted(((e.name, e.stat().st_size) for e in entries if e.is_file()))
    return render_template("upload.html", files=files)


@files_bp.post("/upload")
def upload_files():
    uploads = [f for f in request.files.getlist("file") if f.filename]
    if not uploads:
        abort(400, "No file selected")
    for upload in uploads:
        name = secure_filename(upload.filename)
        if not name:
            abort(400, f"Invalid file name: {upload.filename!r}")
        upload.save(os.path.join(_upload_dir(), name))
    return redirect(url_for("files.upload_page"))


@files_bp.get("/download/<path:name>")
def download(name):
    return send_from_directory(_upload_dir(), name, as_attachment=True)  # blocks path traversal


@files_bp.errorhandler(413)
def too_large(_e):
    return "File too large", 413
