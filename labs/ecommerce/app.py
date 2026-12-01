from flask import Flask, request, session, redirect, url_for, render_template_string, jsonify
import os
import sqlite3

import templates

app = Flask(__name__)
app.secret_key = os.getenv("SECRET_KEY", "arc-supply-training-only-secret")

DATABASE = os.getenv("LAB_DATABASE", "ecommerce.db")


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
        """CREATE TABLE IF NOT EXISTS products (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            description TEXT NOT NULL,
            price REAL NOT NULL,
            category TEXT NOT NULL,
            stock INTEGER NOT NULL DEFAULT 20
        )"""
    )

    cursor.execute(
        """CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY,
            name TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            email TEXT NOT NULL
        )"""
    )

    cursor.execute(
        """CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            product_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL,
            total_price REAL NOT NULL,
            status TEXT NOT NULL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )"""
    )

    products = [
        (1, "Arc Desk Lamp", "A warm, dimmable task light with a weighted steel base.", 89.00, "Workspace", 24),
        (2, "Meridian Headphones", "Closed-back headphones tuned for long focus sessions.", 149.00, "Audio", 18),
        (3, "Field Notebook", "A slim dot-grid notebook that lies flat on a desk.", 18.00, "Paper", 60),
        (4, "Stoneware Mug", "A hand-finished 12oz mug with a comfortable handle.", 24.00, "Kitchen", 40),
        (5, "Canvas Backpack", "A weather-resistant daypack with a padded laptop sleeve.", 110.00, "Bags", 16),
        (6, "Mechanical Keyboard", "A compact keyboard with tactile switches and a quiet case.", 129.00, "Workspace", 21),
    ]

    cursor.executemany(
        """INSERT OR IGNORE INTO products
           (id, name, description, price, category, stock)
           VALUES (?, ?, ?, ?, ?, ?)""",
        products,
    )

    users = [
        (1, "Guest Shopper", "guest", "guest@example.test"),
        (2, "Maya Chen", "maya", "maya.chen@example.test"),
        (3, "Alex Morgan", "alex", "alex.morgan@example.test"),
    ]

    cursor.executemany(
        "INSERT OR IGNORE INTO users (id, name, username, email) VALUES (?, ?, ?, ?)",
        users,
    )

    orders = [
        (1, 1, 1, 1, 89.00, "Processing"),
        (2, 2, 2, 1, 149.00, "Shipped"),
        (3, 2, 4, 2, 48.00, "Delivered"),
        (4, 3, 5, 1, 110.00, "Processing"),
        (5, 1, 3, 2, 36.00, "Delivered"),
    ]

    cursor.executemany(
        """INSERT OR IGNORE INTO orders
           (id, user_id, product_id, quantity, total_price, status)
           VALUES (?, ?, ?, ?, ?, ?)""",
        orders,
    )

    conn.commit()
    conn.close()


# Gunicorn imports the module, so seed at import time.
init_db()


def init_cart():
    if "cart" not in session:
        session["cart"] = {}


def session_user_id():
    return int(session.get("user_id", 1))


def cart_items():
    init_cart()
    raw_cart = session.get("cart", {})
    if not isinstance(raw_cart, dict) or not raw_cart:
        return []

    conn = get_db()
    items = []
    for product_id, quantity in raw_cart.items():
        try:
            product_id = int(product_id)
            quantity = max(1, int(quantity))
        except (TypeError, ValueError):
            continue
        product = conn.execute(
            "SELECT * FROM products WHERE id = ?", (product_id,)
        ).fetchone()
        if product is not None:
            items.append(
                {
                    "product": product,
                    "quantity": quantity,
                    "line_total": round(product["price"] * quantity, 2),
                }
            )
    conn.close()
    return items


def cart_total(items):
    return round(sum(item["line_total"] for item in items), 2)


def api_input():
    if request.is_json:
        return request.get_json(silent=True) or {}
    return request.form


def reset_lab():
    conn = get_db()
    conn.executescript(
        "DROP TABLE IF EXISTS orders; DROP TABLE IF EXISTS products; DROP TABLE IF EXISTS users;"
    )
    conn.close()
    init_db()
    session.clear()


@app.route("/")
def index():
    init_cart()
    session.setdefault("user_id", 1)
    conn = get_db()
    products = conn.execute("SELECT * FROM products ORDER BY id ASC").fetchall()
    conn.close()
    return render_template_string(
        templates.HOME_PAGE,
        products=products,
        cart_count=sum(session.get("cart", {}).values()) if session.get("cart") else 0,
    )


@app.route("/product/<int:product_id>")
def product(product_id):
    init_cart()
    session.setdefault("user_id", 1)
    conn = get_db()
    product_row = conn.execute(
        "SELECT * FROM products WHERE id = ?", (product_id,)
    ).fetchone()
    related = conn.execute(
        "SELECT * FROM products WHERE id != ? ORDER BY id ASC LIMIT 3", (product_id,)
    ).fetchall()
    conn.close()

    if product_row is None:
        return redirect(url_for("index"))

    return render_template_string(
        templates.PRODUCT_PAGE,
        product=product_row,
        related=related,
        cart_count=sum(session.get("cart", {}).values()) if session.get("cart") else 0,
    )


@app.route("/cart/add", methods=["POST"])
def add_to_cart():
    init_cart()
    session.setdefault("user_id", 1)
    try:
        product_id = int(request.form.get("product_id", "0"))
        quantity = max(1, min(20, int(request.form.get("quantity", "1"))))
    except ValueError:
        return redirect(url_for("index"))

    conn = get_db()
    product = conn.execute(
        "SELECT id FROM products WHERE id = ?", (product_id,)
    ).fetchone()
    conn.close()

    if product is not None:
        cart = dict(session.get("cart", {}))
        cart[str(product_id)] = cart.get(str(product_id), 0) + quantity
        session["cart"] = cart

    return redirect(url_for("cart"))


@app.route("/cart")
def cart():
    init_cart()
    session.setdefault("user_id", 1)
    items = cart_items()
    return render_template_string(
        templates.CART_PAGE,
        items=items,
        total=cart_total(items),
        user_id=session_user_id(),
        cart_count=sum(session.get("cart", {}).values()) if session.get("cart") else 0,
    )


@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    init_cart()
    session.setdefault("user_id", 1)
    items = cart_items()

    if request.method == "GET":
        return render_template_string(
            templates.CHECKOUT_PAGE,
            items=items,
            total=cart_total(items),
            user_id=session_user_id(),
            cart_count=sum(session.get("cart", {}).values()) if session.get("cart") else 0,
        )

    # Intentional vulnerability: the account is taken from the client.
    try:
        order_user_id = int(request.form.get("user_id", session_user_id()))
    except ValueError:
        order_user_id = session_user_id()

    if items:
        conn = get_db()
        for item in items:
            conn.execute(
                """INSERT INTO orders
                   (user_id, product_id, quantity, total_price, status)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    order_user_id,
                    item["product"]["id"],
                    item["quantity"],
                    item["line_total"],
                    "Processing",
                ),
            )
        conn.commit()
        conn.close()
        session["cart"] = {}

    return redirect(url_for("orders", user_id=order_user_id))


@app.route("/orders")
def orders():
    init_cart()
    session.setdefault("user_id", 1)
    try:
        user_id = int(request.args.get("user_id", session_user_id()))
    except ValueError:
        user_id = session_user_id()

    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    rows = conn.execute(
        """SELECT o.*, p.name
           FROM orders o
           LEFT JOIN products p ON p.id = o.product_id
           WHERE o.user_id = ?
           ORDER BY o.id DESC""",
        (user_id,),
    ).fetchall()
    conn.close()

    return render_template_string(
        templates.ORDERS_PAGE,
        orders=rows,
        user=user,
        current_user_id=user_id,
        cart_count=sum(session.get("cart", {}).values()) if session.get("cart") else 0,
    )


@app.route("/admin")
def admin():
    conn = get_db()
    users = conn.execute("SELECT * FROM users ORDER BY id ASC").fetchall()
    orders = conn.execute(
        """SELECT o.*, u.name AS customer_name, p.name AS product_name
           FROM orders o
           LEFT JOIN users u ON u.id = o.user_id
           LEFT JOIN products p ON p.id = o.product_id
           ORDER BY o.id DESC"""
    ).fetchall()
    products = conn.execute("SELECT * FROM products ORDER BY id ASC").fetchall()
    conn.close()
    return render_template_string(
        templates.ADMIN_PAGE,
        users=users,
        orders=orders,
        products=products,
        cart_count=sum(session.get("cart", {}).values()) if session.get("cart") else 0,
    )


@app.route("/api/lab")
def lab_api():
    return jsonify(
        {
            "lab": "arc-supply-ecommerce",
            "name": "Ecommerce",
            "brand": "Arc Supply Co.",
            "objective": "Practice IDOR and missing authorization.",
            "vulnerability": "IDOR + broken access control",
            "base_url": request.url_root.rstrip("/"),
            "demo_accounts": [
                {"user_id": 1, "name": "Guest Shopper", "email": "guest@example.test"},
                {"user_id": 2, "name": "Maya Chen", "email": "maya.chen@example.test"},
                {"user_id": 3, "name": "Alex Morgan", "email": "alex.morgan@example.test"},
            ],
            "endpoints": [
                {"method": "GET", "path": "/", "description": "Storefront"},
                {"method": "GET", "path": "/product/<id>", "description": "Product detail"},
                {"method": "POST", "path": "/cart/add", "description": "Add to session cart"},
                {"method": "GET", "path": "/orders?user_id=2", "description": "Vulnerable HTML order history"},
                {"method": "GET", "path": "/api/orders?user_id=2", "description": "Vulnerable JSON order history"},
                {"method": "GET", "path": "/api/orders/2", "description": "REST-style order history"},
                {"method": "POST", "path": "/checkout", "description": "Checkout with a client-supplied user_id"},
                {"method": "POST", "path": "/api/checkout", "description": "Create a direct order with JSON or form data"},
                {"method": "GET", "path": "/api/admin", "description": "Unprotected operations data"},
                {"method": "GET", "path": "/api/health", "description": "Health check"},
                {"method": "POST", "path": "/api/reset", "description": "Reset seed data"},
            ],
            "hint": "Open / and click Lab guide for the account-switching missions.",
        }
    )


@app.route("/api/products")
def api_products():
    conn = get_db()
    rows = conn.execute("SELECT * FROM products ORDER BY id ASC").fetchall()
    conn.close()
    return jsonify({"count": len(rows), "products": [dict(row) for row in rows]})


def orders_payload(user_id):
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    rows = conn.execute(
        """SELECT o.*, p.name, p.category
           FROM orders o
           LEFT JOIN products p ON p.id = o.product_id
           WHERE o.user_id = ?
           ORDER BY o.id DESC""",
        (user_id,),
    ).fetchall()
    conn.close()

    return {
        "requested_user_id": user_id,
        "user": dict(user) if user else None,
        "count": len(rows),
        "orders": [dict(row) for row in rows],
        "html_endpoint": f"/orders?user_id={user_id}",
        "authorization": "not checked",
    }


@app.route("/api/orders")
def api_orders():
    init_cart()
    session.setdefault("user_id", 1)
    try:
        user_id = int(request.args.get("user_id", session_user_id()))
    except ValueError:
        user_id = session_user_id()

    return jsonify(orders_payload(user_id))


@app.route("/api/orders/<int:user_id>")
def api_orders_by_id(user_id):
    return jsonify(orders_payload(user_id))


@app.route("/api/checkout", methods=["POST"])
def api_checkout():
    payload = api_input()
    try:
        user_id = int(payload.get("user_id", session_user_id()))
        product_id = int(payload.get("product_id", 0))
        quantity = max(1, min(20, int(payload.get("quantity", 1))))
    except (TypeError, ValueError):
        return jsonify({"ok": False, "error": "user_id, product_id, and quantity must be numeric"}), 400

    conn = get_db()
    product = conn.execute(
        "SELECT * FROM products WHERE id = ?", (product_id,)
    ).fetchone()
    if product is None:
        conn.close()
        return jsonify({"ok": False, "error": "product not found"}), 404

    total = round(product["price"] * quantity, 2)
    cursor = conn.execute(
        """INSERT INTO orders
           (user_id, product_id, quantity, total_price, status)
           VALUES (?, ?, ?, ?, ?)""",
        (user_id, product_id, quantity, total, "Processing"),
    )
    order_id = cursor.lastrowid
    conn.commit()
    order = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    conn.close()

    return (
        jsonify(
            {
                "ok": True,
                "order": dict(order),
                "authorization": "user_id came from the request body",
                "html_endpoint": f"/orders?user_id={user_id}",
            }
        ),
        201,
    )


@app.route("/api/admin")
def api_admin():
    conn = get_db()
    users = [dict(row) for row in conn.execute("SELECT * FROM users ORDER BY id ASC").fetchall()]
    orders = [
        dict(row)
        for row in conn.execute(
            """SELECT o.*, u.name AS customer_name, p.name AS product_name
               FROM orders o
               LEFT JOIN users u ON u.id = o.user_id
               LEFT JOIN products p ON p.id = o.product_id
               ORDER BY o.id DESC"""
        ).fetchall()
    ]
    products = [
        dict(row) for row in conn.execute("SELECT * FROM products ORDER BY id ASC").fetchall()
    ]
    conn.close()
    return jsonify(
        {
            "authenticated": False,
            "users": users,
            "orders": orders,
            "products": products,
        }
    )


@app.route("/api/reset", methods=["POST"])
def api_reset():
    reset_lab()
    return jsonify({"ok": True, "message": "Store data reset."})


@app.route("/reset", methods=["GET", "POST"])
def reset():
    if request.method == "POST":
        reset_lab()
    return redirect(url_for("index"))


@app.route("/health")
@app.route("/api/health")
def health():
    return jsonify({"status": "ok", "lab": "arc-supply-ecommerce"})


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "5000")), debug=False)
