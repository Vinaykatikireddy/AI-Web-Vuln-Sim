import ui


GUIDE = {
    "title": "Break the sign-in",
    "intro": (
        "Northstar is a small team workspace with a deliberately unsafe login. "
        "Your job is to see how a string-built SQL query can turn a username field "
        "into a database instruction, then learn the pattern that prevents it."
    ),
    "focus": "SQL injection + broken authentication",
    "missions": [
        {
            "title": "Sign in normally",
            "goal": "Start with the known-good path so you have a baseline.",
            "steps": [
                "Use username admin and password password123.",
                "Open the Directory from the workspace navigation.",
            ],
            "observe": "You reach the overview and can search the employee directory.",
        },
        {
            "title": "Bypass the password check",
            "goal": "Make the query return a user without knowing that user's password.",
            "payload": "' OR '1'='1' -- ",
            "steps": [
                "Sign out and put the payload in the username field.",
                "Use any non-empty password, for example x.",
                "Submit the form.",
            ],
            "observe": "The app signs you in as the first row in the users table.",
        },
        {
            "title": "Leak a password column",
            "goal": "Use a UNION query to move a secret into a column the page displays.",
            "payload": "zzz%' UNION SELECT id, name, password, role, email FROM users -- ",
            "steps": [
                "Sign in with the bypass from mission 2.",
                "Open Directory and paste the payload into the search field.",
                "Compare the returned Role values with the normal directory.",
            ],
            "observe": "The UNION rows put each plaintext password into the Role column.",
        },
        {
            "title": "Explain the root cause",
            "goal": "Connect the exploit to the code that made it possible.",
            "steps": [
                "Note that the username is pasted directly into the SQL text.",
                "Read the secure pattern in this guide.",
                "Describe how a placeholder changes the username from SQL code into data.",
            ],
            "observe": "You can explain why input validation alone is weaker than parameterization.",
        },
    ],
    "fix": (
        "Use parameterized queries with placeholders, never f-strings or concatenation for SQL. "
        "Store passwords as slow salted hashes such as Argon2id or bcrypt, compare them with a "
        "constant-time check, and rate-limit repeated sign-in failures."
    ),
    "safety": (
        "The injection only reaches this disposable SQLite database. Use these payloads only "
        "against this training target or systems you own."
    ),
}


LOGIN_CSS = r"""
.auth-shell {
  display: grid;
  grid-template-columns: minmax(0, 1.05fr) minmax(330px, 0.95fr);
  align-items: center;
  gap: 48px;
  min-height: 60vh;
  padding: 12px 0 36px;
}
.auth-aside h1 {
  margin: 14px 0 16px;
  font-size: clamp(2rem, 4.4vw, 3.25rem);
  line-height: 1.06;
  letter-spacing: -0.045em;
}
.auth-aside p {
  max-width: 52ch;
  color: var(--muted);
  font-size: 15px;
  line-height: 1.7;
}
.check-list {
  display: grid;
  gap: 10px;
  margin: 22px 0 0;
  padding: 0;
  list-style: none;
}
.check-list li {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  color: var(--ink);
  font-size: 13.5px;
}
.check-list li::before {
  content: "";
  width: 16px;
  height: 16px;
  flex-shrink: 0;
  margin-top: 2px;
  border: 1px solid color-mix(in srgb, var(--accent) 32%, white);
  border-radius: 50%;
  background: color-mix(in srgb, var(--accent) 12%, white);
  box-shadow: inset 0 0 0 4px #fff;
}
.auth-card {
  width: 100%;
  max-width: 430px;
  justify-self: end;
  padding: 30px;
}
.auth-card h2 {
  margin-bottom: 4px;
  font-size: 23px;
  letter-spacing: -0.03em;
}
.demo-box {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  margin-top: 18px;
  padding: 11px 12px;
  border: 1px dashed var(--line-strong);
  border-radius: 8px;
  background: var(--soft);
  font-size: 12px;
}
.demo-box span { color: var(--muted); }
.demo-box code { background: #fff; border: 1px solid var(--line); }
.profile {
  display: flex;
  align-items: center;
  gap: 12px;
  margin-bottom: 16px;
  padding-bottom: 16px;
  border-bottom: 1px solid var(--line);
}
.avatar {
  display: grid;
  place-items: center;
  width: 46px;
  height: 46px;
  flex-shrink: 0;
  border-radius: 50%;
  background: var(--accent);
  color: #fff;
  font-size: 16px;
  font-weight: 700;
}
.kv {
  display: grid;
  grid-template-columns: 92px 1fr;
  gap: 8px 10px;
  margin: 0;
  font-size: 12.5px;
}
.kv dt { color: var(--muted); }
.kv dd { margin: 0; word-break: break-word; }
.quick-links { display: grid; gap: 8px; margin-top: 16px; }
.quick-link {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  padding: 10px 12px;
  border: 1px solid var(--line);
  border-radius: 8px;
  color: var(--ink);
  font-size: 12.5px;
  font-weight: 600;
}
.quick-link:hover { background: var(--soft); text-decoration: none; }
@media (max-width: 860px) {
  .auth-shell { grid-template-columns: 1fr; gap: 26px; }
  .auth-card { max-width: none; justify-self: start; }
}
"""


LOGIN_PAGE = ui.page(
    title="Sign in · Northstar",
    brand="Northstar",
    tagline="Team workspace",
    nav=[("Sign in", "/"), ("Directory", "/directory")],
    active="/",
    user_chip="",
    accent="#2563eb",
    extra_css=LOGIN_CSS,
    guide=GUIDE,
    body=ui.banner(
        "Northstar sign-in lab",
        "Use the demo account to get in, then open the lab guide to try an authentication bypass.",
    )
    + r"""
<div class="auth-shell">
  <section class="auth-aside">
    <span class="pill pill-accent">Northstar workspace</span>
    <h1>One calm place for your team's customer work.</h1>
    <p>
      Keep accounts, conversations, and the people behind them together. This is a
      dummy product with real training data inside.
    </p>
    <ul class="check-list">
      <li>Shared customer directory with roles and ownership.</li>
      <li>Activity history for every sign-in attempt.</li>
      <li>Simple workspace access for small teams.</li>
    </ul>
  </section>

  <section class="auth-card card">
    <h2>Sign in</h2>
    <p class="muted small">Use your Northstar workspace account.</p>

    {% if error %}
    <div class="alert alert-danger" style="margin-top:16px;">{{ error }}</div>
    {% endif %}

    <form method="post" action="/login" style="margin-top:18px;">
      <div class="field">
        <label for="username">Username</label>
        <input class="input" id="username" name="username" type="text" autocomplete="username" placeholder="you@northstar.test" required>
      </div>
      <div class="field">
        <label for="password">Password</label>
        <input class="input" id="password" name="password" type="password" autocomplete="current-password" placeholder="Enter your password" required>
      </div>
      <button class="btn btn-primary btn-block" type="submit">Sign in</button>
    </form>

    <div class="demo-box">
      <span>Demo account</span>
      <code>admin / password123</code>
    </div>
    <p class="muted small" style="margin-top:12px;">
      No account? Ask a workspace administrator for access.
    </p>
  </section>
</div>
""",
)


DASHBOARD_PAGE = ui.page(
    title="Overview · Northstar",
    brand="Northstar",
    tagline="Team workspace",
    nav=[("Overview", "/dashboard"), ("Directory", "/directory"), ("Sign out", "/logout")],
    active="/dashboard",
    user_chip="Session active",
    accent="#2563eb",
    extra_css=LOGIN_CSS,
    guide=GUIDE,
    body=ui.banner(
        "You are inside the login lab",
        "The sign-in worked. Now try the SQL injection missions, especially the directory search.",
    )
    + r"""
<div class="page-head">
  <div>
    <span class="pill pill-accent">Workspace overview</span>
    <h1>Welcome back, {{ user['name'] }}</h1>
    <p class="lead">Here is what is happening across your Northstar workspace today.</p>
  </div>
  <a class="btn btn-ghost" href="/logout">Sign out</a>
</div>

<div class="metrics">
  <div class="metric"><span>Team members</span><strong>{{ user_count }}</strong></div>
  <div class="metric"><span>Recent sign-ins</span><strong>{{ attempt_count }}</strong></div>
  <div class="metric"><span>Your access</span><strong style="font-size:18px;margin-top:8px;">{{ user['role'] }}</strong></div>
</div>

<div class="split" style="margin-top:20px;">
  <section class="card">
    <div class="card-head">
      <h2>Recent sign-in activity</h2>
      <a class="btn btn-sm" href="/directory">Open directory</a>
    </div>
    <div class="table-wrap">
      <table>
        <thead>
          <tr><th>User</th><th>Result</th><th>Source</th><th>Time</th></tr>
        </thead>
        <tbody>
          {% for attempt in attempts %}
          <tr>
            <td>{{ attempt['username'] }}</td>
            <td>
              {% if attempt['success'] %}
              <span class="pill pill-success">Success</span>
              {% else %}
              <span class="pill pill-danger">Failed</span>
              {% endif %}
            </td>
            <td class="mono small">{{ attempt['ip_address'] }}</td>
            <td class="muted small">{{ attempt['timestamp'] }}</td>
          </tr>
          {% else %}
          <tr><td colspan="4" class="empty">No sign-in activity yet.</td></tr>
          {% endfor %}
        </tbody>
      </table>
    </div>
  </section>

  <aside class="card card-pad">
    <div class="profile">
      <div class="avatar">{{ user['name'][0] }}</div>
      <div>
        <strong>{{ user['name'] }}</strong><br>
        <span class="muted small">{{ user['email'] }}</span>
      </div>
    </div>
    <dl class="kv">
      <dt>Username</dt><dd class="mono">{{ user['username'] }}</dd>
      <dt>Role</dt><dd>{{ user['role'] }}</dd>
      <dt>Member since</dt><dd>{{ user['created_at'] }}</dd>
    </dl>
    <div class="quick-links">
      <a class="quick-link" href="/directory"><span>Employee directory</span><span>&rarr;</span></a>
      <a class="quick-link" href="/admin"><span>Directory API</span><span>&rarr;</span></a>
    </div>
    <p class="muted small" style="margin-top:14px;">
      The API view is intentionally unprotected in this training target.
    </p>
  </aside>
</div>
""",
)


DIRECTORY_PAGE = ui.page(
    title="Directory · Northstar",
    brand="Northstar",
    tagline="Team workspace",
    nav=[("Overview", "/dashboard"), ("Directory", "/directory"), ("Sign out", "/logout")],
    active="/directory",
    user_chip="Session active",
    accent="#2563eb",
    extra_css=LOGIN_CSS,
    guide=GUIDE,
    body=ui.banner(
        "Directory search is intentionally vulnerable",
        "The search text is pasted into a SQL query. Try the bypass and UNION payloads in the lab guide.",
    )
    + r"""
<div class="page-head">
  <div>
    <span class="pill pill-accent">People</span>
    <h1>Employee directory</h1>
    <p class="lead">Search teammates by name or username. This page is the main SQL injection target.</p>
  </div>
  <a class="btn" href="/dashboard">Back to overview</a>
</div>

<section class="card">
  <div class="card-body">
    <form class="searchbar" method="get" action="/directory">
      <input class="input" type="text" name="q" value="{{ q }}" placeholder="Search by name or username">
      <button class="btn btn-primary" type="submit">Search</button>
    </form>
    {% if sql_error %}
    <div class="alert alert-danger" style="margin-top:14px;">
      <strong>Query error:</strong> <code>{{ sql_error }}</code>
    </div>
    {% endif %}
  </div>
  <div class="table-wrap">
    <table>
      <thead>
        <tr><th>ID</th><th>Person</th><th>Username</th><th>Role</th><th></th></tr>
      </thead>
      <tbody>
        {% for row in rows %}
        <tr>
          <td class="muted">{{ row['id'] }}</td>
          <td>
            <strong>{{ row['name'] }}</strong><br>
            <span class="muted small">{{ row['email'] }}</span>
          </td>
          <td class="mono small">{{ row['username'] }}</td>
          <td><span class="pill">{{ row['role'] }}</span></td>
          <td><a class="small" href="/directory?q={{ row['username'] }}">View</a></td>
        </tr>
        {% else %}
        <tr><td colspan="5" class="empty">No teammates matched that search.</td></tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
</section>

<p class="muted small" style="margin-top:14px;">
  Normal search is case-insensitive. The query error panel is shown on purpose so you can learn from syntax mistakes.
</p>
""",
)
