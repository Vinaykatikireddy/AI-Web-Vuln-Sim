import ui


GUIDE = {
    "title": "Break the store",
    "intro": (
        "Arc Supply Co. is a small demo store with a deliberately broken authorization "
        "model. It trusts the account ID that arrives in the URL and in the checkout form, "
        "so one shopper can read or create orders for another account."
    ),
    "focus": "IDOR + missing authorization",
    "missions": [
        {
            "title": "Shop like a normal customer",
            "goal": "Create a baseline order under the guest account.",
            "steps": [
                "Add an item to the cart and open the cart page.",
                "Continue to checkout and place the order.",
                "Notice which account number is shown in the order history.",
            ],
            "observe": "The new order belongs to account 1, the guest session.",
        },
        {
            "title": "Read another shopper's orders",
            "goal": "Use the URL parameter to switch the account being displayed.",
            "payload": "/orders?user_id=2",
            "steps": [
                "Open your own order history.",
                "Change the user_id value in the address bar from 1 to 2.",
                "Compare the customer name and order rows.",
            ],
            "observe": "Maya Chen's seeded orders appear even though you never signed in as her.",
        },
        {
            "title": "Create an order for someone else",
            "goal": "Tamper with the account ID that the checkout form submits.",
            "payload": "<input type=\"hidden\" name=\"user_id\" value=\"1\">",
            "steps": [
                "Add a new item and open checkout.",
                "Inspect the Place order form with your browser developer tools.",
                "Change the hidden user_id value from 1 to 2 and submit.",
            ],
            "observe": "The confirmation lands on /orders?user_id=2 and the new order belongs to Maya.",
        },
        {
            "title": "Open the unprotected console",
            "goal": "Find an admin view that never checks who is asking.",
            "payload": "/admin",
            "steps": [
                "Open /admin in a new tab while still a guest.",
                "Inspect the users, products, and all-orders tables.",
            ],
            "observe": "The operations console renders with no sign-in or role check.",
        },
        {
            "title": "Explain the fix",
            "goal": "Connect the broken access control to the request data.",
            "steps": [
                "List every place the app accepts a user_id from the client.",
                "Read the secure pattern in this guide.",
                "Describe how server-side authorization changes the request flow.",
            ],
            "observe": "You can explain why hiding a field is not the same as protecting it.",
        },
    ],
    "fix": (
        "Derive the current account from the authenticated session, never from a query "
        "parameter or hidden form field. Check authorization on every order and admin "
        "route, use unguessable order identifiers, and return 404 or 403 rather than "
        "revealing another user's data."
    ),
    "safety": (
        "The store uses fake products and fake orders. Changing an account ID only affects "
        "this local lab database, which can be reset from the guide."
    ),
}


ECOM_CSS = r"""
.shop-hero {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(280px, 0.85fr);
  align-items: center;
  gap: 34px;
  padding: 14px 0 34px;
}
.shop-hero h1 {
  margin: 12px 0 14px;
  font-size: clamp(2.1rem, 4.7vw, 3.4rem);
  line-height: 1.05;
  letter-spacing: -0.05em;
}
.hero-tiles {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}
.hero-tile {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  min-height: 116px;
  padding: 14px;
  border: 1px solid var(--line);
  border-radius: 9px;
  background: var(--surface);
}
.hero-tile:nth-child(1) { background: #eef2ff; }
.hero-tile:nth-child(2) { background: #f0fdfa; }
.hero-tile:nth-child(3) { background: #fff7ed; }
.hero-tile:nth-child(4) { background: #f8fafc; }
.hero-tile span { color: var(--muted); font-size: 11px; font-weight: 600; }
.hero-tile strong { font-size: 15px; letter-spacing: -0.02em; }
.product-grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 16px;
}
.product-card { overflow: hidden; }
.product-media {
  position: relative;
  display: flex;
  align-items: center;
  justify-content: center;
  height: 164px;
  border-bottom: 1px solid var(--line);
  text-decoration: none;
}
.product-media:hover { text-decoration: none; filter: saturate(1.1); }
.product-letter {
  font-size: 58px;
  font-weight: 700;
  letter-spacing: -0.07em;
  opacity: 0.85;
}
.product-cat {
  position: absolute;
  left: 10px;
  bottom: 10px;
  padding: 3px 7px;
  border: 1px solid rgba(255, 255, 255, 0.8);
  border-radius: 999px;
  background: rgba(255, 255, 255, 0.72);
  color: #344054;
  font-size: 10px;
  font-weight: 600;
}
.product-body { padding: 16px; }
.product-body h3 { font-size: 15px; letter-spacing: -0.015em; }
.product-desc {
  min-height: 42px;
  margin-top: 5px;
  color: var(--muted);
  font-size: 12.5px;
  line-height: 1.55;
}
.product-foot {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-top: 14px;
}
.price { font-size: 15px; font-weight: 700; letter-spacing: -0.02em; }
.back-link {
  display: inline-block;
  margin-bottom: 16px;
  color: var(--muted);
  font-size: 12.5px;
  font-weight: 600;
}
.product-detail {
  display: grid;
  grid-template-columns: minmax(0, 1.05fr) minmax(0, 0.95fr);
  gap: 32px;
  align-items: start;
}
.detail-media {
  display: flex;
  align-items: center;
  justify-content: center;
  min-height: 380px;
  border: 1px solid var(--line);
  border-radius: 12px;
}
.detail-media span {
  font-size: 120px;
  font-weight: 700;
  letter-spacing: -0.08em;
  opacity: 0.8;
}
.detail-copy h1 {
  margin: 10px 0 12px;
  font-size: clamp(1.9rem, 3.8vw, 2.8rem);
  line-height: 1.1;
  letter-spacing: -0.04em;
}
.price-xl {
  margin: 18px 0 4px;
  font-size: 27px;
  font-weight: 700;
  letter-spacing: -0.035em;
}
.detail-copy .lead { font-size: 14px; }
.buy-form {
  display: flex;
  align-items: flex-end;
  gap: 10px;
  margin-top: 22px;
  padding-top: 18px;
  border-top: 1px solid var(--line);
}
.buy-form .field { width: 90px; margin-bottom: 0; }
.cart-table td { vertical-align: middle; }
.line-product { display: flex; align-items: center; gap: 10px; }
.mini-tile {
  display: grid;
  place-items: center;
  width: 38px;
  height: 38px;
  flex-shrink: 0;
  border-radius: 7px;
  background: var(--soft);
  color: var(--accent);
  font-size: 15px;
  font-weight: 700;
}
.summary-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 7px 0;
  color: var(--muted);
  font-size: 13px;
}
.summary-row.total {
  margin-top: 8px;
  padding-top: 13px;
  border-top: 1px solid var(--line);
  color: var(--ink);
  font-size: 16px;
  font-weight: 700;
}
.order-card {
  padding: 16px 18px;
  border: 1px solid var(--line);
  border-radius: 9px;
  background: var(--surface);
}
.order-card + .order-card { margin-top: 10px; }
.order-top {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 6px;
}
.order-top strong { font-size: 14px; letter-spacing: -0.01em; }
.order-meta {
  display: flex;
  gap: 16px;
  flex-wrap: wrap;
  color: var(--muted);
  font-size: 12px;
}
.admin-grid { display: grid; gap: 20px; }
.admin-table { margin-top: 10px; }
@media (max-width: 900px) {
  .shop-hero, .product-detail { grid-template-columns: 1fr; }
  .product-grid { grid-template-columns: repeat(2, minmax(0, 1fr)); }
}
@media (max-width: 620px) {
  .product-grid { grid-template-columns: 1fr; }
  .detail-media { min-height: 240px; }
  .detail-media span { font-size: 86px; }
  .buy-form { flex-wrap: wrap; }
}
"""


HOME_PAGE = ui.page(
    title="Arc Supply Co. · Everyday gear",
    brand="Arc Supply Co.",
    tagline="Everyday tools for focused work",
    nav=[("Shop", "/"), ("Cart", "/cart"), ("Orders", "/orders"), ("Admin", "/admin")],
    active="/",
    user_chip="Guest session",
    accent="#4f46e5",
    extra_css=ECOM_CSS,
    guide=GUIDE,
    body=ui.banner(
        "Arc Supply is a guided IDOR lab",
        "Orders and checkout trust an account ID from the client. Open the guide for the exact account-switching tests.",
    )
    + r"""
<div class="shop-hero">
  <div>
    <span class="pill pill-accent">New season · desk essentials</span>
    <h1>Everyday gear for focused work.</h1>
    <p class="lead">
      Simple, durable objects for the desk and the commute. This is a demo storefront;
      every product and order in it is fictional training data.
    </p>
    <div style="display:flex;gap:9px;flex-wrap:wrap;margin-top:20px;">
      <a class="btn btn-primary" href="#products">Browse the shop</a>
      <a class="btn" href="/orders">View your orders</a>
    </div>
  </div>
  <div class="hero-tiles" aria-hidden="true">
    <div class="hero-tile"><span>Desk</span><strong>Warm light</strong></div>
    <div class="hero-tile"><span>Audio</span><strong>Deep focus</strong></div>
    <div class="hero-tile"><span>Carry</span><strong>Daily loadout</strong></div>
    <div class="hero-tile"><span>Paper</span><strong>Good notes</strong></div>
  </div>
</div>

<div class="section" id="products">
  <div class="section-head">
    <div>
      <h2>Shop the collection</h2>
      <p>{{ products|length }} products · Cart has {{ cart_count }} item{% if cart_count != 1 %}s{% endif %}</p>
    </div>
    <a class="btn btn-sm" href="/cart">Open cart</a>
  </div>

  <div class="product-grid">
    {% for product in products %}
    <article class="product-card card">
      <a class="product-media" href="/product/{{ product['id'] }}" style="background:hsl({{ (product['id'] * 47) % 360 }} 42% 94%);color:hsl({{ (product['id'] * 47) % 360 }} 35% 36%);">
        <span class="product-letter">{{ product['name'][0] }}</span>
        <span class="product-cat">{{ product['category'] }}</span>
      </a>
      <div class="product-body">
        <h3><a href="/product/{{ product['id'] }}" style="color:var(--ink);">{{ product['name'] }}</a></h3>
        <p class="product-desc">{{ product['description'] }}</p>
        <div class="product-foot">
          <span class="price">${{ '%.2f'|format(product['price']) }}</span>
          <a class="btn btn-sm" href="/product/{{ product['id'] }}">View</a>
        </div>
      </div>
    </article>
    {% endfor %}
  </div>
</div>

<div class="section">
  <div class="section-head">
    <div>
      <h2>Small store, small print</h2>
      <p>Free returns for 30 days. Demo orders are stored in a local SQLite database.</p>
    </div>
    <span class="pill">Dummy checkout</span>
  </div>
</div>
""",
)


PRODUCT_PAGE = ui.page(
    title="Product · Arc Supply Co.",
    brand="Arc Supply Co.",
    tagline="Everyday tools for focused work",
    nav=[("Shop", "/"), ("Cart", "/cart"), ("Orders", "/orders"), ("Admin", "/admin")],
    active="/",
    user_chip="Guest session",
    accent="#4f46e5",
    extra_css=ECOM_CSS,
    guide=GUIDE,
    body=ui.banner(
        "Product detail",
        "Add this item to the cart, then practice the order-history and checkout tampering missions.",
    )
    + r"""
<a class="back-link" href="/">&larr; Back to shop</a>

<div class="product-detail">
  <div class="detail-media" style="background:hsl({{ (product['id'] * 47) % 360 }} 42% 94%);color:hsl({{ (product['id'] * 47) % 360 }} 35% 36%);">
    <span>{{ product['name'][0] }}</span>
  </div>
  <div class="detail-copy">
    <span class="pill pill-accent">{{ product['category'] }}</span>
    <h1>{{ product['name'] }}</h1>
    <p class="lead">{{ product['description'] }}</p>
    <div class="price-xl">${{ '%.2f'|format(product['price']) }}</div>
    <p class="muted small">{{ product['stock'] }} in stock · ships in 2–3 business days</p>

    <form class="buy-form" method="post" action="/cart/add">
      <input type="hidden" name="product_id" value="{{ product['id'] }}">
      <div class="field">
        <label for="quantity">Qty</label>
        <input class="input" id="quantity" name="quantity" type="number" min="1" max="20" value="1">
      </div>
      <button class="btn btn-primary" type="submit">Add to cart</button>
    </form>

    <div class="card card-pad" style="margin-top:20px;">
      <p class="muted small" style="margin:0;">
        Cart currently holds {{ cart_count }} item{% if cart_count != 1 %}s{% endif %}.
        <a href="/cart">Review cart</a>
      </p>
    </div>
  </div>
</div>

<div class="section">
  <div class="section-head">
    <div><h2>You might also like</h2><p>More pieces from the same collection.</p></div>
  </div>
  <div class="product-grid">
    {% for item in related %}
    <article class="product-card card">
      <a class="product-media" href="/product/{{ item['id'] }}" style="background:hsl({{ (item['id'] * 47) % 360 }} 42% 94%);color:hsl({{ (item['id'] * 47) % 360 }} 35% 36%);">
        <span class="product-letter">{{ item['name'][0] }}</span>
        <span class="product-cat">{{ item['category'] }}</span>
      </a>
      <div class="product-body">
        <h3><a href="/product/{{ item['id'] }}" style="color:var(--ink);">{{ item['name'] }}</a></h3>
        <div class="product-foot">
          <span class="price">${{ '%.2f'|format(item['price']) }}</span>
          <a class="btn btn-sm" href="/product/{{ item['id'] }}">View</a>
        </div>
      </div>
    </article>
    {% endfor %}
  </div>
</div>
""",
)


CART_PAGE = ui.page(
    title="Cart · Arc Supply Co.",
    brand="Arc Supply Co.",
    tagline="Everyday tools for focused work",
    nav=[("Shop", "/"), ("Cart", "/cart"), ("Orders", "/orders"), ("Admin", "/admin")],
    active="/cart",
    user_chip="Guest session",
    accent="#4f46e5",
    extra_css=ECOM_CSS,
    guide=GUIDE,
    body=ui.banner(
        "Your cart is tied to a client-visible account",
        "The checkout form carries account ID {{ user_id }}. Mission 3 shows how to change it.",
    )
    + r"""
<div class="page-head">
  <div>
    <span class="pill pill-accent">Cart</span>
    <h1>Your cart</h1>
    <p class="lead">Review the gear before checkout. Account #{{ user_id }} is the current session.</p>
  </div>
  <a class="btn" href="/">Keep shopping</a>
</div>

{% if items %}
<div class="split">
  <section class="card">
    <div class="card-head"><h2>{{ items|length }} line item{% if items|length != 1 %}s{% endif %}</h2></div>
    <div class="table-wrap">
      <table class="cart-table">
        <thead><tr><th>Product</th><th>Qty</th><th>Unit</th><th>Total</th></tr></thead>
        <tbody>
          {% for item in items %}
          <tr>
            <td>
              <div class="line-product">
                <span class="mini-tile">{{ item['product']['name'][0] }}</span>
                <span><a href="/product/{{ item['product']['id'] }}" style="color:var(--ink);font-weight:600;">{{ item['product']['name'] }}</a><br><span class="muted small">{{ item['product']['category'] }}</span></span>
              </div>
            </td>
            <td>{{ item['quantity'] }}</td>
            <td>${{ '%.2f'|format(item['product']['price']) }}</td>
            <td><strong>${{ '%.2f'|format(item['line_total']) }}</strong></td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
  </section>

  <aside class="card card-pad">
    <h2 style="font-size:16px;letter-spacing:-0.02em;">Order summary</h2>
    <div class="summary-row"><span>Subtotal</span><span>${{ '%.2f'|format(total) }}</span></div>
    <div class="summary-row"><span>Shipping</span><span>Free</span></div>
    <div class="summary-row total"><span>Total</span><span>${{ '%.2f'|format(total) }}</span></div>
    <a class="btn btn-primary btn-block" href="/checkout" style="margin-top:18px;">Continue to checkout</a>
    <p class="muted small" style="margin-top:12px;">No real payment is processed in this lab.</p>
  </aside>
</div>
{% else %}
<div class="card empty">
  <p>Your cart is empty.</p>
  <p style="margin-top:12px;"><a class="btn btn-primary" href="/">Browse products</a></p>
</div>
{% endif %}
""",
)


CHECKOUT_PAGE = ui.page(
    title="Checkout · Arc Supply Co.",
    brand="Arc Supply Co.",
    tagline="Everyday tools for focused work",
    nav=[("Shop", "/"), ("Cart", "/cart"), ("Orders", "/orders"), ("Admin", "/admin")],
    active="/cart",
    user_chip="Guest session",
    accent="#4f46e5",
    extra_css=ECOM_CSS,
    guide=GUIDE,
    body=ui.banner(
        "Checkout trusts a hidden account field",
        "Place a normal order first, then use the lab guide to change the submitted user_id.",
    )
    + r"""
<div class="page-head">
  <div>
    <span class="pill pill-accent">Checkout</span>
    <h1>Review and place order</h1>
    <p class="lead">The order will be written to account #{{ user_id }}.</p>
  </div>
  <a class="btn" href="/cart">Back to cart</a>
</div>

{% if items %}
<div class="split">
  <section class="card card-pad">
    <h2 style="font-size:16px;letter-spacing:-0.02em;margin-bottom:12px;">Delivery details</h2>
    <form method="post" action="/checkout">
      <input type="hidden" name="user_id" value="{{ user_id }}">
      <div class="grid grid-2">
        <div class="field"><label for="ship-name">Full name</label><input class="input" id="ship-name" name="ship_name" type="text" value="Guest Shopper"></div>
        <div class="field"><label for="ship-email">Email</label><input class="input" id="ship-email" name="ship_email" type="email" value="guest@example.test"></div>
      </div>
      <div class="field"><label for="ship-address">Address</label><input class="input" id="ship-address" name="ship_address" type="text" value="18 Demo Street"></div>
      <div class="grid grid-2">
        <div class="field"><label for="ship-city">City</label><input class="input" id="ship-city" name="ship_city" type="text" value="Testville"></div>
        <div class="field"><label for="ship-zip">Postal code</label><input class="input" id="ship-zip" name="ship_zip" type="text" value="00000"></div>
      </div>
      <button class="btn btn-primary" type="submit">Place order</button>
    </form>
  </section>

  <aside class="card card-pad">
    <h2 style="font-size:16px;letter-spacing:-0.02em;margin-bottom:12px;">Order summary</h2>
    {% for item in items %}
    <div class="summary-row"><span>{{ item['product']['name'] }} × {{ item['quantity'] }}</span><span>${{ '%.2f'|format(item['line_total']) }}</span></div>
    {% endfor %}
    <div class="summary-row total"><span>Total</span><span>${{ '%.2f'|format(total) }}</span></div>
    <p class="muted small" style="margin-top:12px;">Account field: <code>user_id={{ user_id }}</code></p>
  </aside>
</div>
{% else %}
<div class="card empty">
  <p>There is nothing to check out.</p>
  <p style="margin-top:12px;"><a class="btn btn-primary" href="/">Browse products</a></p>
</div>
{% endif %}
""",
)


ORDERS_PAGE = ui.page(
    title="Orders · Arc Supply Co.",
    brand="Arc Supply Co.",
    tagline="Everyday tools for focused work",
    nav=[("Shop", "/"), ("Cart", "/cart"), ("Orders", "/orders"), ("Admin", "/admin")],
    active="/orders",
    user_chip="Guest session",
    accent="#4f46e5",
    extra_css=ECOM_CSS,
    guide=GUIDE,
    body=ui.banner(
        "The account number is in the URL",
        "This page renders whatever user_id you put in the query string. Try changing it to 2.",
    )
    + r"""
<div class="page-head">
  <div>
    <span class="pill pill-accent">Order history</span>
    <h1>Orders</h1>
    <p class="lead">
      Viewing account number #{{ current_user_id }}{% if user %} · {{ user['name'] }} · {{ user['email'] }}{% else %} · unknown account{% endif %}.
    </p>
  </div>
  <a class="btn" href="/">Back to shop</a>
</div>

{% if orders %}
<section>
  {% for order in orders %}
  <article class="order-card">
    <div class="order-top">
      <strong>Order #{{ order['id'] }} · {{ order['name'] or 'Removed product' }}</strong>
      <span class="pill {% if order['status'] == 'Delivered' %}pill-success{% elif order['status'] == 'Shipped' %}pill-accent{% else %}pill-warn{% endif %}">{{ order['status'] }}</span>
    </div>
    <div class="order-meta">
      <span>Account #{{ order['user_id'] }}</span>
      <span>Qty {{ order['quantity'] }}</span>
      <span>${{ '%.2f'|format(order['total_price']) }}</span>
      <span>{{ order['created_at'] }}</span>
    </div>
  </article>
  {% endfor %}
</section>
{% else %}
<div class="card empty">
  <p>No orders found for account #{{ current_user_id }}.</p>
  <p class="small" style="margin-top:8px;">Try <a href="/orders?user_id=2">/orders?user_id=2</a>.</p>
</div>
{% endif %}

<p class="muted small" style="margin-top:14px;">
  Secure stores derive this account from the signed-in session and check ownership before returning each order.
</p>
""",
)


ADMIN_PAGE = ui.page(
    title="Operations · Arc Supply Co.",
    brand="Arc Supply Co.",
    tagline="Everyday tools for focused work",
    nav=[("Shop", "/"), ("Cart", "/cart"), ("Orders", "/orders"), ("Admin", "/admin")],
    active="/admin",
    user_chip="Guest session",
    accent="#4f46e5",
    extra_css=ECOM_CSS,
    guide=GUIDE,
    body=ui.banner(
        "The operations console has no access control",
        "Open this page as a guest and note how much customer and order data is exposed.",
    )
    + r"""
<div class="page-head">
  <div>
    <span class="pill pill-danger">Unprotected view</span>
    <h1>Operations console</h1>
    <p class="lead">Internal store data for the training environment. No sign-in is required.</p>
  </div>
  <a class="btn" href="/">Back to shop</a>
</div>

<div class="admin-grid">
  <section class="card">
    <div class="card-head"><h2>Customers</h2><span class="pill">{{ users|length }} records</span></div>
    <div class="table-wrap">
      <table>
        <thead><tr><th>ID</th><th>Name</th><th>Username</th><th>Email</th></tr></thead>
        <tbody>
          {% for user in users %}
          <tr><td class="muted">{{ user['id'] }}</td><td>{{ user['name'] }}</td><td class="mono small">{{ user['username'] }}</td><td>{{ user['email'] }}</td></tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
  </section>

  <section class="card">
    <div class="card-head"><h2>All orders</h2><span class="pill">{{ orders|length }} records</span></div>
    <div class="table-wrap">
      <table>
        <thead><tr><th>Order</th><th>Customer</th><th>Product</th><th>Qty</th><th>Total</th><th>Status</th></tr></thead>
        <tbody>
          {% for order in orders %}
          <tr>
            <td class="muted">{{ order['id'] }}</td>
            <td>{{ order['customer_name'] or 'Unknown' }} <span class="muted small">({{ order['user_id'] }})</span></td>
            <td>{{ order['product_name'] or 'Removed' }}</td>
            <td>{{ order['quantity'] }}</td>
            <td>${{ '%.2f'|format(order['total_price']) }}</td>
            <td><span class="pill">{{ order['status'] }}</span></td>
          </tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
  </section>

  <section class="card">
    <div class="card-head"><h2>Catalog</h2><span class="pill">{{ products|length }} products</span></div>
    <div class="table-wrap">
      <table>
        <thead><tr><th>ID</th><th>Product</th><th>Category</th><th>Price</th><th>Stock</th></tr></thead>
        <tbody>
          {% for product in products %}
          <tr><td class="muted">{{ product['id'] }}</td><td>{{ product['name'] }}</td><td>{{ product['category'] }}</td><td>${{ '%.2f'|format(product['price']) }}</td><td>{{ product['stock'] }}</td></tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
  </section>
</div>
""",
)
