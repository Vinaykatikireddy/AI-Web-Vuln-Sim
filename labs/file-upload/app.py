from flask import (
    Flask,
    request,
    jsonify,
    render_template_string,
    redirect,
    url_for,
    send_from_directory,
    abort,
)
import base64
import binascii
import os
import uuid

import templates

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "pixvault-training-only-secret")

UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "uploads")


@app.after_request
def api_cors(response):
    if request.path.startswith("/api/"):
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        response.headers["Cache-Control"] = "no-store"
    return response


ALLOWED_EXTENSIONS = {"txt", "pdf", "png", "jpg", "jpeg", "gif"}
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = MAX_CONTENT_LENGTH
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

EXECUTABLE_EXTENSIONS = {
    "php",
    "php3",
    "php4",
    "php5",
    "phtml",
    "phar",
    "jsp",
    "asp",
    "aspx",
    "cgi",
    "pl",
    "py",
    "sh",
}


def allowed_file(filename):
    """Intentional weakness: only the last extension is checked."""
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def extension_of(filename):
    return filename.rsplit(".", 1)[1].lower() if "." in filename else ""


def format_size(size):
    if size < 1024:
        return f"{size} B"
    if size < 1024 * 1024:
        return f"{size / 1024:.1f} KB"
    return f"{size / (1024 * 1024):.1f} MB"


def inspect_bytes(data):
    """Look for a few harmless signatures so we can explain the simulated risk."""
    text = data[:8192].decode("utf-8", errors="ignore").lower()
    signals = []
    if "<?php" in text or "<?=" in text:
        signals.append("PHP code")
    if "<script" in text:
        signals.append("HTML script tag")
    if "onerror=" in text or "javascript:" in text:
        signals.append("script event handler")
    if "<html" in text or "<!doctype html" in text:
        signals.append("HTML document")
    return signals


def has_double_executable_extension(filename):
    parts = filename.lower().split(".")
    return len(parts) > 2 and any(part in EXECUTABLE_EXTENSIONS for part in parts[1:-1])


def describe_file(path, original_name=None):
    stored_name = os.path.basename(path)
    try:
        size = os.path.getsize(path)
    except OSError:
        size = 0

    signals = []
    try:
        with open(path, "rb") as handle:
            signals = inspect_bytes(handle.read(8192))
    except OSError:
        signals = []

    display_name = original_name or stored_name
    double_extension = has_double_executable_extension(display_name)
    return {
        "name": stored_name,
        "original": display_name,
        "extension": extension_of(display_name),
        "size": size,
        "size_label": format_size(size),
        "signals": signals,
        "double_extension": double_extension,
        "risk": bool(signals) or double_extension,
    }


def list_files():
    files = []
    for name in sorted(os.listdir(UPLOAD_FOLDER)):
        path = os.path.join(UPLOAD_FOLDER, name)
        if os.path.isfile(path):
            files.append(describe_file(path))
    return files


def simulation_note(extension, signals, double_extension):
    if "PHP code" in signals:
        return (
            "The file contains PHP code. On a host that maps this extension to PHP, "
            "the code could run. On PixVault it is stored as a static file and is never executed."
        )
    if signals:
        return (
            "The file contains active web content. If a browser opens it inline from the "
            "same site, that content may run. Nothing is executed by this Flask target."
        )
    if double_extension:
        return (
            "The filename hides an executable extension behind an allowed one. A "
            "misconfigured server might still route it to a script handler."
        )
    return "No executable signature was detected, but the server did not verify the file type."


def save_bytes(data, original_name):
    if not allowed_file(original_name):
        return None, "That file type is not accepted. Try txt, pdf, png, jpg, jpeg, or gif."

    signals = inspect_bytes(data)
    double_extension = has_double_executable_extension(original_name)

    extension = extension_of(original_name)
    stored_name = f"{uuid.uuid4().hex}.{extension}"
    path = os.path.join(UPLOAD_FOLDER, stored_name)
    with open(path, "wb") as handle:
        handle.write(data)

    meta = describe_file(path, original_name=original_name)
    return {
        "filename": stored_name,
        "original": original_name,
        "size_label": meta["size_label"],
        "extension": extension,
        "signals": signals,
        "double_extension": double_extension,
        "risk": bool(signals) or double_extension,
        "simulation": simulation_note(extension, signals, double_extension),
    }, None


def save_upload(uploaded, original_name):
    return save_bytes(uploaded.read(), original_name)


def clear_uploads():
    for name in os.listdir(UPLOAD_FOLDER):
        path = os.path.join(UPLOAD_FOLDER, name)
        if os.path.isfile(path):
            try:
                os.remove(path)
            except OSError:
                pass


@app.route("/")
def home():
    return render_template_string(templates.HOME_PAGE, files=list_files()[:4])


@app.route("/upload")
def upload_form():
    return render_template_string(templates.UPLOAD_PAGE)


@app.route("/upload", methods=["POST"])
def upload_file():
    if "file" not in request.files:
        return render_template_string(templates.UPLOAD_PAGE, error="Choose a file to upload.")

    uploaded = request.files["file"]
    if not uploaded or uploaded.filename == "":
        return render_template_string(templates.UPLOAD_PAGE, error="Choose a file to upload.")

    original_name = os.path.basename(uploaded.filename)
    result, error = save_upload(uploaded, original_name)
    if error:
        return render_template_string(templates.UPLOAD_PAGE, error=error)

    return render_template_string(templates.SUCCESS_PAGE, **result)


@app.route("/uploads/<filename>")
def uploaded_file(filename):
    # The file is served as static content. It is never executed by this app.
    path = os.path.join(UPLOAD_FOLDER, filename)
    if not os.path.isfile(path):
        abort(404)

    ext = extension_of(filename)
    if ext in {"png", "jpg", "jpeg", "gif"}:
        return send_from_directory(UPLOAD_FOLDER, filename)
    return send_from_directory(UPLOAD_FOLDER, filename, as_attachment=True)


@app.route("/admin")
def admin():
    # Intentional vulnerability: no authentication or authorization.
    return render_template_string(templates.ADMIN_PAGE, files=list_files())


@app.route("/api/lab")
def lab_api():
    return jsonify(
        {
            "lab": "pixvault-upload",
            "name": "File Upload",
            "brand": "PixVault",
            "objective": "Practice unsafe file-upload validation with simulated execution.",
            "vulnerability": "Unrestricted file upload + missing authorization",
            "base_url": request.url_root.rstrip("/"),
            "endpoints": [
                {"method": "GET", "path": "/", "description": "Upload service home"},
                {"method": "GET", "path": "/upload", "description": "Multipart upload form"},
                {"method": "POST", "path": "/upload", "description": "Vulnerable HTML upload"},
                {"method": "GET", "path": "/uploads/<stored_name>", "description": "Public uploaded file"},
                {"method": "POST", "path": "/api/upload", "description": "Multipart or JSON upload API"},
                {"method": "GET", "path": "/api/files", "description": "List stored files"},
                {"method": "GET", "path": "/api/admin", "description": "Unprotected file listing"},
                {"method": "GET", "path": "/api/health", "description": "Health check"},
                {"method": "POST", "path": "/api/reset", "description": "Clear uploads"},
            ],
            "accepted_extensions": sorted(ALLOWED_EXTENSIONS),
            "execution": "disabled; the risk report is simulated",
            "hint": "Open / and click Lab guide for a safe double-extension PHP test.",
        }
    )


@app.route("/api/files")
def api_files():
    files = list_files()
    return jsonify(
        {
            "count": len(files),
            "files": files,
            "authenticated": False,
            "execution": "disabled",
        }
    )


@app.route("/api/upload", methods=["POST"])
def api_upload():
    if "file" in request.files and request.files["file"].filename:
        uploaded = request.files["file"]
        original_name = os.path.basename(uploaded.filename)
        result, error = save_upload(uploaded, original_name)
    else:
        payload = request.get_json(silent=True) if request.is_json else request.form
        payload = payload or {}
        original_name = os.path.basename(str(payload.get("filename", "")))
        if not original_name:
            return jsonify({"ok": False, "error": "provide a multipart 'file' or a JSON filename"}), 400

        encoded = payload.get("content_base64")
        if encoded:
            try:
                data = base64.b64decode(str(encoded), validate=True)
            except (binascii.Error, ValueError):
                return jsonify({"ok": False, "error": "content_base64 is not valid base64"}), 400
        else:
            data = str(payload.get("content", "")).encode("utf-8")

        result, error = save_bytes(data, original_name)

    if error:
        return jsonify({"ok": False, "error": error}), 400

    result["ok"] = True
    result["url"] = f"/uploads/{result['filename']}"
    result["execution"] = "disabled"
    return jsonify(result), 201


@app.route("/api/admin")
def api_admin():
    files = list_files()
    return jsonify(
        {
            "authenticated": False,
            "count": len(files),
            "files": files,
        }
    )


@app.route("/api/reset", methods=["POST"])
def api_reset():
    clear_uploads()
    return jsonify({"ok": True, "message": "Uploads cleared."})


@app.route("/reset", methods=["GET", "POST"])
def reset():
    if request.method == "POST":
        clear_uploads()
    return redirect(url_for("home"))


@app.route("/health")
@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "lab": "pixvault-upload"})


@app.errorhandler(413)
def too_large(_error):
    message = "That upload is larger than the 16 MB training limit."
    if request.path.startswith("/api/"):
        return jsonify({"ok": False, "error": message}), 413
    return render_template_string(templates.UPLOAD_PAGE, error=message), 413


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False)
