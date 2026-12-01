import ui


GUIDE = {
    "title": "Break the writing app",
    "intro": (
        "The Signal is a small publishing app that trusts the wrong pieces of text. "
        "You will make the search box reflect HTML, then store HTML in a post and a "
        "comment so it runs when another reader opens the page."
    ),
    "focus": "Reflected XSS + stored XSS",
    "missions": [
        {
            "title": "Find the reflection",
            "goal": "See where your search text appears in the response.",
            "steps": [
                "Search for a normal word such as security.",
                "Look at the results heading and the search field.",
                "Use View Source to compare the two places.",
            ],
            "observe": "The query is printed back into the page without HTML escaping.",
        },
        {
            "title": "Trigger reflected XSS",
            "goal": "Make the search result execute a tiny piece of JavaScript.",
            "payload": "<img src=x onerror=alert('reflected')>",
            "steps": [
                "Paste the payload into the search box and submit.",
                "Watch for the alert and inspect the results heading.",
            ],
            "observe": "The browser runs the onerror handler because the query is rendered with |safe.",
        },
        {
            "title": "Store XSS in a post",
            "goal": "Save HTML that runs when any visitor opens the post list.",
            "payload": "<img src=x onerror=alert('stored')>",
            "steps": [
                "Open Write and create a post using the payload as the body.",
                "Return to the home page and open the new post.",
                "Reload the home page as a second reader.",
            ],
            "observe": "The payload runs from the database every time the post is rendered.",
        },
        {
            "title": "Store XSS in a comment",
            "goal": "Repeat the attack through a lower-trust input.",
            "payload": "<img src=x onerror=alert('comment')>",
            "steps": [
                "Open any post and submit the payload as a comment.",
                "Reload the post page.",
            ],
            "observe": "The comment body is also marked safe, so it executes in the post context.",
        },
        {
            "title": "Explain the fix",
            "goal": "Connect the browser behavior to the server-side rendering choice.",
            "steps": [
                "Find the |safe filters in the templates.",
                "Read the secure pattern in this guide.",
                "Explain why escaping is usually the default and why sanitizing is needed if HTML is allowed.",
            ],
            "observe": "You can describe the difference between output encoding and input validation.",
        },
    ],
    "fix": (
        "Keep Jinja autoescaping enabled for all user content. If rich text is required, "
        "sanitize it with a strict allowlist after parsing, and add a Content-Security-Policy "
        "that blocks inline scripts. Never use |safe on data that a user can control."
    ),
    "safety": (
        "Use only alert() in this lab. The stored content is disposable and the reset button "
        "restores the seeded posts."
    ),
}


BLOG_CSS = r"""
.masthead {
  display: grid;
  grid-template-columns: minmax(0, 1.2fr) minmax(280px, 0.8fr);
  align-items: end;
  gap: 32px;
  margin-bottom: 26px;
  padding: 12px 0 30px;
  border-bottom: 1px solid var(--line);
}
.masthead h1 {
  margin: 12px 0 12px;
  font-size: clamp(2.1rem, 4.8vw, 3.5rem);
  line-height: 1.04;
  letter-spacing: -0.05em;
}
.masthead .lead { max-width: 58ch; }
.masthead .searchbar { justify-self: end; }
.post-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 18px;
}
.post-card { overflow: hidden; }
.post-card-body { padding: 22px; }
.post-meta {
  display: flex;
  align-items: center;
  gap: 9px;
  flex-wrap: wrap;
  margin-bottom: 12px;
  color: var(--muted);
  font-size: 11.5px;
}
.post-card h2 {
  margin-bottom: 9px;
  font-size: 21px;
  line-height: 1.25;
  letter-spacing: -0.025em;
}
.post-card h2 a { color: var(--ink); }
.post-card h2 a:hover { color: var(--accent); }
.post-excerpt {
  max-height: 132px;
  overflow: hidden;
  color: var(--muted);
  font-size: 13.5px;
  line-height: 1.65;
  white-space: pre-wrap;
}
.read-more {
  display: inline-block;
  margin-top: 14px;
  font-size: 12.5px;
  font-weight: 700;
}
.article {
  max-width: 780px;
  margin: 0 auto;
  overflow: hidden;
}
.article-body { padding: 30px; }
.article h1 {
  margin: 12px 0 18px;
  font-size: clamp(1.8rem, 4vw, 2.8rem);
  line-height: 1.12;
  letter-spacing: -0.04em;
}
.article-content {
  color: var(--ink);
  font-size: 15px;
  line-height: 1.75;
  white-space: pre-wrap;
}
.article-content p { margin-bottom: 14px; }
.comments { max-width: 780px; margin: 20px auto 0; }
.comment {
  padding: 16px 0;
  border-bottom: 1px solid var(--line);
}
.comment:last-child { border-bottom: 0; }
.comment-meta {
  display: flex;
  align-items: center;
  gap: 9px;
  flex-wrap: wrap;
  margin-bottom: 5px;
  color: var(--muted);
  font-size: 11.5px;
}
.comment-meta strong { color: var(--ink); font-size: 12.5px; }
.comment-body {
  color: var(--ink);
  font-size: 13.5px;
  line-height: 1.65;
  white-space: pre-wrap;
}
.search-summary {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  flex-wrap: wrap;
  margin-bottom: 18px;
}
.search-result {
  padding: 16px 18px;
  border: 1px solid var(--line);
  border-radius: 9px;
  background: var(--surface);
}
.search-result + .search-result { margin-top: 10px; }
.search-result h2 { margin: 4px 0 5px; font-size: 17px; letter-spacing: -0.02em; }
.search-result h2 a { color: var(--ink); }
.search-result p {
  color: var(--muted);
  font-size: 13px;
  line-height: 1.6;
  white-space: pre-wrap;
}
@media (max-width: 760px) {
  .masthead { grid-template-columns: 1fr; align-items: start; }
  .masthead .searchbar { justify-self: stretch; }
  .post-grid { grid-template-columns: 1fr; }
  .article-body { padding: 22px; }
}
"""


INDEX_PAGE = ui.page(
    title="The Signal · Engineering notes",
    brand="The Signal",
    tagline="Independent engineering journal",
    nav=[("Home", "/"), ("Search", "/search"), ("Write", "/create")],
    active="/",
    accent="#0f766e",
    extra_css=BLOG_CSS,
    guide=GUIDE,
    body=ui.banner(
        "The Signal is a guided XSS lab",
        "Search text and post bodies are rendered as HTML here. Open the lab guide for safe test payloads.",
    )
    + r"""
<div class="masthead">
  <div>
    <span class="pill pill-accent">Independent engineering journal</span>
    <h1>Notes on building software that holds up.</h1>
    <p class="lead">
      Practical writing about reliability, security, and the small decisions that make
      a product easier to trust. All bylines and posts on this site are dummy data.
    </p>
  </div>
  <form class="searchbar" method="get" action="/search">
    <input class="input" type="text" name="q" placeholder="Search the archive">
    <button class="btn btn-primary" type="submit">Search</button>
  </form>
</div>

<div class="post-grid">
  {% for post in posts %}
  <article class="post-card card">
    <div class="post-card-body">
      <div class="post-meta">
        <span class="pill">{{ post['author'] }}</span>
        <span>{{ post['created_at'] }}</span>
        <span>{{ post['comment_count'] }} comment{% if post['comment_count'] != 1 %}s{% endif %}</span>
      </div>
      <h2><a href="/post/{{ post['id'] }}">{{ post['title'] }}</a></h2>
      <div class="post-excerpt">{{ post['content']|safe }}</div>
      <a class="read-more" href="/post/{{ post['id'] }}">Read post &rarr;</a>
    </div>
  </article>
  {% else %}
  <div class="card empty" style="grid-column:1/-1;">No posts yet. Use Write to create one.</div>
  {% endfor %}
</div>

<div class="section">
  <div class="section-head">
    <div>
      <h2>About this publication</h2>
      <p>A deliberately small app for practicing XSS with realistic content.</p>
    </div>
    <a class="btn btn-sm" href="/search">Browse archive</a>
  </div>
</div>
""",
)


SEARCH_PAGE = ui.page(
    title="Search · The Signal",
    brand="The Signal",
    tagline="Independent engineering journal",
    nav=[("Home", "/"), ("Search", "/search"), ("Write", "/create")],
    active="/search",
    accent="#0f766e",
    extra_css=BLOG_CSS,
    guide=GUIDE,
    body=ui.banner(
        "The search heading reflects your text",
        "Try the reflected XSS payload from the guide, then inspect the page source.",
    )
    + r"""
<div class="page-head">
  <div>
    <span class="pill pill-accent">Archive search</span>
    {% if q %}
    <h1>Results for &ldquo;{{ q|safe }}&rdquo;</h1>
    {% else %}
    <h1>Search the archive</h1>
    {% endif %}
    <p class="lead">{{ posts|length }} post{% if posts|length != 1 %}s{% endif %} matched your query.</p>
  </div>
  <a class="btn" href="/">Back to home</a>
</div>

<form class="searchbar" method="get" action="/search" style="margin-bottom:20px;">
  <input class="input" type="text" name="q" value="{{ q }}" placeholder="Search titles, authors, and posts">
  <button class="btn btn-primary" type="submit">Search</button>
</form>

<div class="search-results">
  {% for post in posts %}
  <article class="search-result">
    <div class="post-meta">
      <span class="pill">{{ post['author'] }}</span>
      <span>{{ post['created_at'] }}</span>
    </div>
    <h2><a href="/post/{{ post['id'] }}">{{ post['title'] }}</a></h2>
    <p>{{ post['content']|safe }}</p>
  </article>
  {% else %}
  <div class="card empty">No posts matched. Try a shorter search term.</div>
  {% endfor %}
</div>
""",
)


POST_PAGE = ui.page(
    title="Post · The Signal",
    brand="The Signal",
    tagline="Independent engineering journal",
    nav=[("Home", "/"), ("Search", "/search"), ("Write", "/create")],
    active="/",
    accent="#0f766e",
    extra_css=BLOG_CSS,
    guide=GUIDE,
    body=ui.banner(
        "This post body and its comments accept HTML",
        "Store a harmless test payload, then reload the page to see how stored XSS behaves.",
    )
    + r"""
<article class="article card">
  <div class="article-body">
    <div class="post-meta">
      <span class="pill">{{ post['author'] }}</span>
      <span>{{ post['created_at'] }}</span>
      <span>Post #{{ post['id'] }}</span>
    </div>
    <h1>{{ post['title'] }}</h1>
    <div class="article-content">{{ post['content']|safe }}</div>
  </div>
</article>

<section class="comments card">
  <div class="card-head">
    <h2>Comments ({{ comments|length }})</h2>
    <a class="btn btn-sm" href="/">All posts</a>
  </div>
  <div class="card-body">
    {% for comment in comments %}
    <div class="comment">
      <div class="comment-meta">
        <strong>{{ comment['author'] }}</strong>
        <span>{{ comment['created_at'] }}</span>
      </div>
      <div class="comment-body">{{ comment['content']|safe }}</div>
    </div>
    {% else %}
    <p class="muted small">No comments yet. Be the first reader to respond.</p>
    {% endfor %}
  </div>
</section>

<section class="card" style="max-width:780px;margin:20px auto 0;">
  <div class="card-head"><h2>Leave a comment</h2></div>
  <div class="card-body">
    <form method="post" action="/post/{{ post['id'] }}/comment">
      <div class="field">
        <label for="comment-author">Name</label>
        <input class="input" id="comment-author" name="author" type="text" placeholder="Anonymous">
      </div>
      <div class="field">
        <label for="comment-content">Comment</label>
        <textarea class="textarea" id="comment-content" name="content" placeholder="Share a thought..." required></textarea>
      </div>
      <button class="btn btn-primary" type="submit">Post comment</button>
    </form>
  </div>
</section>
""",
)


CREATE_PAGE = ui.page(
    title="Write · The Signal",
    brand="The Signal",
    tagline="Independent engineering journal",
    nav=[("Home", "/"), ("Search", "/search"), ("Write", "/create")],
    active="/create",
    accent="#0f766e",
    extra_css=BLOG_CSS,
    guide=GUIDE,
    body=ui.banner(
        "Write a post for the archive",
        "The body is rendered as HTML on the home and post pages. The lab guide shows a harmless stored-XSS test.",
    )
    + r"""
<div class="page-head">
  <div>
    <span class="pill pill-accent">New post</span>
    <h1>Write for The Signal</h1>
    <p class="lead">A small editor for a small publication. Submissions appear immediately.</p>
  </div>
  <a class="btn" href="/">Cancel</a>
</div>

{% if error %}
<div class="alert alert-danger" style="margin-bottom:18px;">{{ error }}</div>
{% endif %}

<section class="card" style="max-width:780px;">
  <div class="card-body">
    <form method="post" action="/create">
      <div class="field">
        <label for="post-title">Title</label>
        <input class="input" id="post-title" name="title" type="text" value="{{ title or '' }}" required>
      </div>
      <div class="field">
        <label for="post-author">Author</label>
        <input class="input" id="post-author" name="author" type="text" value="{{ author or '' }}" placeholder="Anonymous">
      </div>
      <div class="field">
        <label for="post-content">Body</label>
        <textarea class="textarea" id="post-content" name="content" style="min-height:240px;" required>{{ content or '' }}</textarea>
        <span class="hint">Plain text and basic HTML are accepted.</span>
      </div>
      <button class="btn btn-primary" type="submit">Publish post</button>
    </form>
  </div>
</section>
""",
)


NOT_FOUND_PAGE = ui.page(
    title="Not found · The Signal",
    brand="The Signal",
    tagline="Independent engineering journal",
    nav=[("Home", "/"), ("Search", "/search"), ("Write", "/create")],
    active="/",
    accent="#0f766e",
    extra_css=BLOG_CSS,
    guide=GUIDE,
    body=r"""
<div class="card empty" style="max-width:640px;margin:40px auto;">
  <h1 style="font-size:28px;letter-spacing:-0.03em;margin-bottom:8px;">Post not found</h1>
  <p class="muted">That post may have been reset. Return to the archive to continue.</p>
  <p style="margin-top:16px;"><a class="btn btn-primary" href="/">Back to home</a></p>
</div>
""",
)
