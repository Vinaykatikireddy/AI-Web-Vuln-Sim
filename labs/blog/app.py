from flask import Flask, request, render_template_string, redirect, url_for, jsonify
import os
import sqlite3

import templates

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "the-signal-training-only-secret")

DATABASE = os.getenv("LAB_DATABASE", "blog.db")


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
        """CREATE TABLE IF NOT EXISTS posts (
            id INTEGER PRIMARY KEY,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            author TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )"""
    )

    cursor.execute(
        """CREATE TABLE IF NOT EXISTS comments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            post_id INTEGER NOT NULL,
            author TEXT NOT NULL,
            content TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )"""
    )

    posts = [
        (
            1,
            "Designing a calm incident response",
            "An incident is a bad time to discover that nobody knows who owns the runbook. "
            "We walk through a small response plan: one incident lead, one scribe, a shared "
            "timeline, and a short list of decisions that can be made without a meeting.",
            "Maya Chen",
        ),
        (
            2,
            "The case for boring authentication",
            "Passwordless login is useful, but most teams still need a dependable password "
            "path for administrators and recovery. The basics matter: slow hashes, rate "
            "limits, clear error messages, and a tested reset flow.",
            "Alex Morgan",
        ),
        (
            3,
            "What a good bug report teaches",
            "The best reports do not just prove a bug exists. They explain the smallest "
            "reproduction, the impact on a real person, and the change that would make the "
            "problem impossible to repeat.",
            "Priya Shah",
        ),
    ]

    cursor.executemany(
        """INSERT OR IGNORE INTO posts (id, title, content, author)
           VALUES (?, ?, ?, ?)""",
        posts,
    )

    comments = [
        (1, 1, "Sam Rivera", "The single scribe rule made a big difference for our team."),
        (2, 2, "Maya Chen", "Recovery paths are where most auth designs get thin."),
    ]

    cursor.executemany(
        """INSERT OR IGNORE INTO comments (id, post_id, author, content)
           VALUES (?, ?, ?, ?)""",
        comments,
    )

    conn.commit()
    conn.close()


# Gunicorn imports this module, so seed the database at import time.
init_db()


def get_posts():
    conn = get_db()
    rows = conn.execute(
        """SELECT p.*,
                  (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id) AS comment_count
           FROM posts p
           ORDER BY p.id DESC"""
    ).fetchall()
    conn.close()
    return rows


def api_input():
    if request.is_json:
        return request.get_json(silent=True) or {}
    return request.form


def reset_lab():
    conn = get_db()
    conn.executescript(
        "DROP TABLE IF EXISTS comments; DROP TABLE IF EXISTS posts;"
    )
    conn.close()
    init_db()


@app.route("/")
def index():
    # The scanner's generic XSS pass appends query parameters to the base URL.
    # Route those parameters into the real search page without changing the
    # normal home-page flow.
    for key in ("search", "q", "comment", "username", "author", "title", "id"):
        if key in request.args:
            return redirect(url_for("search", q=request.args.get(key)))

    return render_template_string(templates.INDEX_PAGE, posts=get_posts())


@app.route("/search")
def search():
    q = request.args.get("q", request.args.get("search", "")).strip()
    if q:
        like = f"%{q}%"
        conn = get_db()
        rows = conn.execute(
            """SELECT p.*,
                      (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id) AS comment_count
               FROM posts p
               WHERE p.title LIKE ? OR p.content LIKE ? OR p.author LIKE ?
               ORDER BY p.id DESC""",
            (like, like, like),
        ).fetchall()
        conn.close()
    else:
        rows = get_posts()

    return render_template_string(templates.SEARCH_PAGE, q=q, posts=rows)


@app.route("/post/<int:post_id>")
def view_post(post_id):
    conn = get_db()
    post = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    comments = conn.execute(
        "SELECT * FROM comments WHERE post_id = ? ORDER BY id ASC", (post_id,)
    ).fetchall()
    conn.close()

    if post is None:
        return render_template_string(templates.NOT_FOUND_PAGE), 404

    return render_template_string(templates.POST_PAGE, post=post, comments=comments)


@app.route("/create", methods=["GET", "POST"])
def create_post():
    if request.method == "GET":
        return render_template_string(templates.CREATE_PAGE)

    title = request.form.get("title", "").strip()
    author = request.form.get("author", "").strip() or "Anonymous"
    content = request.form.get("content", "").strip()

    if not title or not content:
        return render_template_string(
            templates.CREATE_PAGE,
            error="A title and body are required.",
            title=title,
            author=author,
            content=content,
        )

    conn = get_db()
    cursor = conn.execute(
        "INSERT INTO posts (title, content, author) VALUES (?, ?, ?)",
        (title, content, author),
    )
    post_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return redirect(url_for("view_post", post_id=post_id))


@app.route("/post/<int:post_id>/comment", methods=["POST"])
def add_comment(post_id):
    author = request.form.get("author", "").strip() or "Anonymous"
    content = request.form.get("content", "").strip()

    if content:
        conn = get_db()
        conn.execute(
            "INSERT INTO comments (post_id, author, content) VALUES (?, ?, ?)",
            (post_id, author, content),
        )
        conn.commit()
        conn.close()

    return redirect(url_for("view_post", post_id=post_id))


@app.route("/api/lab")
def lab_api():
    return jsonify(
        {
            "lab": "the-signal-blog",
            "name": "Blog",
            "brand": "The Signal",
            "objective": "Practice reflected and stored XSS.",
            "vulnerability": "Reflected XSS + stored XSS",
            "base_url": request.url_root.rstrip("/"),
            "endpoints": [
                {"method": "GET", "path": "/", "description": "Post list"},
                {"method": "GET", "path": "/search?q=", "description": "Vulnerable reflected search page"},
                {"method": "GET", "path": "/post/<id>", "description": "Post and comment page"},
                {"method": "POST", "path": "/create", "description": "Create a post"},
                {"method": "POST", "path": "/post/<id>/comment", "description": "Add a comment"},
                {"method": "GET", "path": "/api/search?q=", "description": "JSON search results"},
                {"method": "GET", "path": "/api/posts", "description": "List posts"},
                {"method": "POST", "path": "/api/posts", "description": "Create a post with JSON or form data"},
                {"method": "GET", "path": "/api/posts/<id>", "description": "Post and comments as JSON"},
                {"method": "POST", "path": "/api/posts/<id>/comments", "description": "Create a comment"},
                {"method": "GET", "path": "/api/health", "description": "Health check"},
                {"method": "POST", "path": "/api/reset", "description": "Reset seed data"},
            ],
            "xss_note": "The HTML search heading and post/comment bodies are rendered with Jinja |safe.",
            "hint": "Open / and click Lab guide for harmless XSS payloads.",
        }
    )


@app.route("/api/search")
def api_search():
    q = request.args.get("q", request.args.get("search", "")).strip()
    if q:
        like = f"%{q}%"
        conn = get_db()
        rows = conn.execute(
            """SELECT p.*,
                      (SELECT COUNT(*) FROM comments c WHERE c.post_id = p.id) AS comment_count
               FROM posts p
               WHERE p.title LIKE ? OR p.content LIKE ? OR p.author LIKE ?
               ORDER BY p.id DESC""",
            (like, like, like),
        ).fetchall()
        conn.close()
    else:
        rows = get_posts()

    return jsonify(
        {
            "q": q,
            "count": len(rows),
            "results": [dict(row) for row in rows],
            "html_endpoint": "/search?q=",
            "note": "Open the HTML endpoint for the intentionally unescaped reflection.",
        }
    )


@app.route("/api/posts", methods=["GET", "POST"])
def api_posts():
    if request.method == "GET":
        rows = get_posts()
        return jsonify({"count": len(rows), "posts": [dict(row) for row in rows]})

    payload = api_input()
    title = str(payload.get("title", "")).strip()
    author = str(payload.get("author", "")).strip() or "Anonymous"
    content = str(payload.get("content", "")).strip()

    if not title or not content:
        return jsonify({"ok": False, "error": "title and content are required"}), 400

    conn = get_db()
    cursor = conn.execute(
        "INSERT INTO posts (title, content, author) VALUES (?, ?, ?)",
        (title, content, author),
    )
    post_id = cursor.lastrowid
    conn.commit()
    post = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    conn.close()

    return (
        jsonify(
            {
                "ok": True,
                "post": dict(post),
                "html_endpoint": f"/post/{post_id}",
                "note": "The stored body is rendered with |safe in the HTML view.",
            }
        ),
        201,
    )


@app.route("/api/posts/<int:post_id>")
def api_post(post_id):
    conn = get_db()
    post = conn.execute("SELECT * FROM posts WHERE id = ?", (post_id,)).fetchone()
    comments = conn.execute(
        "SELECT * FROM comments WHERE post_id = ? ORDER BY id ASC", (post_id,)
    ).fetchall()
    conn.close()

    if post is None:
        return jsonify({"ok": False, "error": "post not found"}), 404

    return jsonify(
        {
            "ok": True,
            "post": dict(post),
            "comments": [dict(comment) for comment in comments],
            "html_endpoint": f"/post/{post_id}",
        }
    )


@app.route("/api/posts/<int:post_id>/comments", methods=["POST"])
def api_add_comment(post_id):
    payload = api_input()
    author = str(payload.get("author", "")).strip() or "Anonymous"
    content = str(payload.get("content", "")).strip()

    if not content:
        return jsonify({"ok": False, "error": "content is required"}), 400

    conn = get_db()
    cursor = conn.execute(
        "INSERT INTO comments (post_id, author, content) VALUES (?, ?, ?)",
        (post_id, author, content),
    )
    conn.commit()
    comment = conn.execute(
        "SELECT * FROM comments WHERE id = ?", (cursor.lastrowid,)
    ).fetchone()
    conn.close()

    return (
        jsonify(
            {
                "ok": True,
                "comment": dict(comment),
                "html_endpoint": f"/post/{post_id}",
                "note": "Comment bodies are rendered with |safe in the HTML view.",
            }
        ),
        201,
    )


@app.route("/api/reset", methods=["POST"])
def api_reset():
    reset_lab()
    return jsonify({"ok": True, "message": "Blog lab data reset."})


@app.route("/reset", methods=["GET", "POST"])
def reset():
    if request.method == "POST":
        reset_lab()
    return redirect(url_for("index"))


@app.route("/health")
@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "lab": "the-signal-blog"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False)
