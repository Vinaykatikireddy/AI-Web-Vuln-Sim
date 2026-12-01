from flask import Flask, request, jsonify, render_template_string, session, redirect, url_for
import os
import sqlite3

import templates

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "northstar-training-only-secret")

DATABASE = os.getenv("LAB_DATABASE", "login.db")


@app.after_request
def api_cors(response):
    if request.path.startswith("/api/"):
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type"
        response.headers["Access-Control-Allow-Methods"] = "GET, POST, OPTIONS"
        response.headers["Cache-Control"] = "no-store"
    return response


def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_db()
    cursor = conn.cursor()

    cursor.execute(
        """CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL,
            email TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )"""
    )

    cursor.execute(
        """CREATE TABLE IF NOT EXISTS login_attempts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT,
            success BOOLEAN,
            ip_address TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )"""
    )

    demo_users = [
        (1, "Alex Morgan", "admin", "password123", "Administrator", "alex.morgan@northstar.test"),
        (2, "Maya Chen", "maya", "spring2024", "Analyst", "maya.chen@northstar.test"),
        (3, "Sam Rivera", "sam", "letmein", "Support", "sam.rivera@northstar.test"),
        (4, "Priya Shah", "priya", "northstar!", "Designer", "priya.shah@northstar.test"),
    ]

    cursor.executemany(
        """INSERT OR IGNORE INTO users
           (id, name, username, password, role, email)
           VALUES (?, ?, ?, ?, ?, ?)""",
        demo_users,
    )

    conn.commit()
    conn.close()


# Gunicorn imports the module, so initialize at import time as well as on reset.
init_db()


def log_attempt(username, success, ip_address):
    try:
        conn = get_db()
        conn.execute(
            "INSERT INTO login_attempts (username, success, ip_address) VALUES (?, ?, ?)",
            (username, bool(success), ip_address),
        )
        conn.commit()
        conn.close()
    except sqlite3.Error:
        # The lab should stay usable even if an attacker damages the log table.
        pass


def api_input():
    if request.is_json:
        return request.get_json(silent=True) or {}
    return request.form


def reset_lab():
    conn = get_db()
    conn.executescript(
        "DROP TABLE IF EXISTS users; DROP TABLE IF EXISTS login_attempts;"
    )
    conn.close()
    init_db()
    session.clear()


@app.route("/")
def index():
    # Give the scanner and API clients a query-string route into the vulnerable
    # directory while keeping the normal sign-in page unchanged.
    for key in ("search", "q", "username", "user", "id", "admin", "password"):
        if key in request.args:
            return redirect(url_for("directory", q=request.args.get(key)))

    if session.get("user_id"):
        return redirect(url_for("dashboard"))
    return render_template_string(templates.LOGIN_PAGE)


@app.route("/login", methods=["POST"])
def login():
    username = request.form.get("username", "")
    password = request.form.get("password", "")

    # Intentional vulnerability: user input is concatenated into SQL text.
    query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{password}'"

    try:
        conn = get_db()
        user = conn.execute(query).fetchone()
        conn.close()
    except sqlite3.Error:
        log_attempt(username, False, request.remote_addr or "unknown")
        return render_template_string(
            templates.LOGIN_PAGE,
            error="Invalid username or password.",
        )

    if user is None:
        log_attempt(username, False, request.remote_addr or "unknown")
        return render_template_string(
            templates.LOGIN_PAGE,
            error="Invalid username or password.",
        )

    session["user_id"] = user["id"]
    session["username"] = user["username"]
    session["name"] = user["name"]
    session["role"] = user["role"]
    log_attempt(username, True, request.remote_addr or "unknown")
    return redirect(url_for("dashboard"))


@app.route("/dashboard")
def dashboard():
    if not session.get("user_id"):
        return redirect(url_for("index"))

    conn = get_db()
    user = conn.execute(
        "SELECT * FROM users WHERE id = ?", (session["user_id"],)
    ).fetchone()
    user_count = conn.execute("SELECT COUNT(*) AS count FROM users").fetchone()["count"]
    attempt_count = conn.execute(
        "SELECT COUNT(*) AS count FROM login_attempts"
    ).fetchone()["count"]
    attempts = conn.execute(
        "SELECT * FROM login_attempts ORDER BY id DESC LIMIT 6"
    ).fetchall()
    conn.close()

    if user is None:
        session.clear()
        return redirect(url_for("index"))

    return render_template_string(
        templates.DASHBOARD_PAGE,
        user=user,
        user_count=user_count,
        attempt_count=attempt_count,
        attempts=attempts,
    )


@app.route("/directory")
def directory():
    q = request.args.get("q", request.args.get("search", ""))
    rows = []
    sql_error = None

    # Intentional vulnerability: the search term is concatenated into SQL.
    # The directory is also publicly reachable so automated scanners can test
    # the same page without first completing the login flow.
    query = (
        "SELECT id, name, username, role, email FROM users "
        f"WHERE name LIKE '%{q}%' OR username LIKE '%{q}%'"
    )

    try:
        conn = get_db()
        rows = conn.execute(query).fetchall()
        conn.close()
    except sqlite3.Error as exc:
        sql_error = f"SQL syntax error: {exc}"

    return render_template_string(
        templates.DIRECTORY_PAGE,
        q=q,
        rows=rows,
        sql_error=sql_error,
    )


@app.route("/admin")
def admin_directory():
    """Small JSON view used by the scanner and by curious learners.

    Intentional weakness: this JSON endpoint does not check the session.
    """
    q = request.args.get("q", request.args.get("search", ""))
    query = (
        "SELECT id, name, username, role, email FROM users "
        f"WHERE name LIKE '%{q}%' OR username LIKE '%{q}%'"
    )

    try:
        conn = get_db()
        rows = [dict(row) for row in conn.execute(query).fetchall()]
        conn.close()
        return jsonify({"ok": True, "query": query, "rows": rows, "count": len(rows)})
    except sqlite3.Error as exc:
        return (
            jsonify(
                {
                    "ok": False,
                    "query": query,
                    "error": f"SQL syntax error: {exc}",
                    "rows": [],
                }
            ),
            400,
        )


@app.route("/api/lab")
def lab_api():
    return jsonify(
        {
            "lab": "northstar-login",
            "name": "Simple Login",
            "brand": "Northstar",
            "objective": "Practice SQL injection and weak authentication.",
            "vulnerability": "SQL injection + weak authentication",
            "base_url": request.url_root.rstrip("/"),
            "demo_credentials": {"username": "admin", "password": "password123"},
            "endpoints": [
                {"method": "GET", "path": "/", "description": "Sign-in page"},
                {"method": "POST", "path": "/login", "description": "Vulnerable HTML login form"},
                {"method": "GET", "path": "/directory?q=", "description": "Vulnerable HTML directory search"},
                {"method": "GET", "path": "/api/directory?q=", "description": "JSON directory search"},
                {"method": "POST", "path": "/api/login", "description": "JSON/form login"},
                {"method": "GET", "path": "/api/me", "description": "Current session"},
                {"method": "GET", "path": "/admin?q=", "description": "Unprotected JSON directory"},
                {"method": "GET", "path": "/api/health", "description": "Health check"},
                {"method": "POST", "path": "/api/reset", "description": "Reset seed data"},
            ],
            "hint": "Open / and click Lab guide for copy-ready payloads.",
        }
    )


@app.route("/api/directory")
def api_directory():
    q = request.args.get("q", request.args.get("search", ""))
    query = (
        "SELECT id, name, username, role, email FROM users "
        f"WHERE name LIKE '%{q}%' OR username LIKE '%{q}%'"
    )
    try:
        conn = get_db()
        rows = [dict(row) for row in conn.execute(query).fetchall()]
        conn.close()
        return jsonify({"ok": True, "query": query, "rows": rows, "count": len(rows)})
    except sqlite3.Error as exc:
        return jsonify(
            {
                "ok": False,
                "query": query,
                "error": f"SQL syntax error: {exc}",
                "rows": [],
            }
        )


@app.route("/api/login", methods=["POST"])
def api_login():
    payload = api_input()
    username = payload.get("username", "")
    password = payload.get("password", "")
    query = f"SELECT * FROM users WHERE username = '{username}' AND password = '{password}'"

    try:
        conn = get_db()
        user = conn.execute(query).fetchone()
        conn.close()
    except sqlite3.Error as exc:
        log_attempt(username, False, request.remote_addr or "unknown")
        return jsonify(
            {
                "authenticated": False,
                "query": query,
                "error": f"SQL syntax error: {exc}",
            }
        ), 401

    if user is None:
        log_attempt(username, False, request.remote_addr or "unknown")
        return jsonify({"authenticated": False, "query": query}), 401

    session["user_id"] = user["id"]
    session["username"] = user["username"]
    session["name"] = user["name"]
    session["role"] = user["role"]
    log_attempt(username, True, request.remote_addr or "unknown")
    return jsonify(
        {
            "authenticated": True,
            "query": query,
            "user": {
                "id": user["id"],
                "name": user["name"],
                "username": user["username"],
                "role": user["role"],
                "email": user["email"],
            },
            "redirect": "/dashboard",
        }
    )


@app.route("/api/me")
def api_me():
    if not session.get("user_id"):
        return jsonify({"authenticated": False}), 401

    conn = get_db()
    user = conn.execute(
        "SELECT id, name, username, role, email, created_at FROM users WHERE id = ?",
        (session["user_id"],),
    ).fetchone()
    conn.close()

    if user is None:
        session.clear()
        return jsonify({"authenticated": False}), 401

    return jsonify({"authenticated": True, "user": dict(user)})


@app.route("/api/reset", methods=["POST"])
def api_reset():
    reset_lab()
    return jsonify({"ok": True, "message": "Login lab data reset."})


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("index"))


@app.route("/reset", methods=["GET", "POST"])
def reset():
    if request.method == "POST":
        reset_lab()
    return redirect(url_for("index"))


@app.route("/health")
@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "lab": "northstar-login"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False)
