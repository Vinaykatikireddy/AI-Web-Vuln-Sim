import ui


GUIDE = {
    "title": "Break the uploader",
    "intro": (
        "PixVault is a small file transfer service that validates only the last "
        "extension of a filename. You will upload misleading files, watch the server "
        "accept them, and see a safe simulation of how a misconfigured host could turn "
        "that into code execution."
    ),
    "focus": "Unsafe file upload (simulated execution)",
    "missions": [
        {
            "title": "Upload a normal file",
            "goal": "Establish a baseline with a harmless file.",
            "steps": [
                "Open Upload and choose a small text, image, or PDF file.",
                "Submit it and open the file link on the success page.",
                "Return to the home page and find it in Recent files.",
            ],
            "observe": "The file is stored under a random name and is publicly reachable.",
        },
        {
            "title": "Hide code behind an allowed extension",
            "goal": "Make the server accept a file whose content is executable on some hosts.",
            "payload": "<?php echo \"hello from the lab\"; ?>",
            "steps": [
                "Save the payload as a file named team-photo.php.jpg.",
                "Upload it through the normal form.",
                "Read the simulated risk report on the success page.",
            ],
            "observe": "The upload is accepted because the last extension is .jpg, and the report flags PHP code.",
        },
        {
            "title": "Try active browser content",
            "goal": "See how weak validation also accepts client-side code.",
            "payload": "<script>alert('upload')</script>",
            "steps": [
                "Save the payload in a file named notes.jpg.",
                "Upload it and open the stored file link.",
            ],
            "observe": "The server accepted the file and the report flags a script tag. PixVault serves images statically, so nothing executes here.",
        },
        {
            "title": "Open the file console",
            "goal": "Find the upload listing that has no authentication.",
            "payload": "/admin",
            "steps": [
                "Open /admin in a new tab while signed out.",
                "Inspect every stored file and its stored name.",
            ],
            "observe": "The console shows the whole upload directory without a login.",
        },
        {
            "title": "Explain the fix",
            "goal": "Separate filename checks from content and execution controls.",
            "steps": [
                "List what the app checked and what it did not check.",
                "Read the secure pattern in this guide.",
                "Describe why disabling script execution is a separate control from validation.",
            ],
            "observe": "You can explain defence in depth for file uploads.",
        },
    ],
    "fix": (
        "Verify the real content type, not just the filename. Re-encode images, store files "
        "outside the web root, generate server-side names with a safe extension, serve with "
        "Content-Disposition and a restrictive Content-Type, disable script execution in the "
        "upload directory, require authorization, and scan uploads."
    ),
    "safety": (
        "PixVault never executes uploaded files. The PHP and JavaScript payloads are stored as "
        "plain bytes and the risk report is a simulation, so no shell is created. Use only "
        "harmless test strings."
    ),
}


UPLOAD_CSS = r"""
.drop-hero {
  display: grid;
  grid-template-columns: minmax(0, 1.12fr) minmax(280px, 0.88fr);
  align-items: center;
  gap: 34px;
  padding: 14px 0 34px;
}
.drop-hero h1 {
  margin: 12px 0 14px;
  font-size: clamp(2.1rem, 4.6vw, 3.3rem);
  line-height: 1.06;
  letter-spacing: -0.05em;
}
.upload-visual {
  position: relative;
  min-height: 268px;
  padding: 22px;
  border: 1px solid var(--line);
  border-radius: 13px;
  background: linear-gradient(145deg, #ecfeff, #f8fafc 62%);
}
.visual-card {
  position: absolute;
  width: 180px;
  padding: 12px;
  border: 1px solid var(--line);
  border-radius: 9px;
  background: var(--surface);
  box-shadow: 0 8px 22px rgba(16, 24, 40, 0.08);
}
.visual-card:nth-child(1) { top: 30px; left: 24px; transform: rotate(-3deg); }
.visual-card:nth-child(2) { top: 96px; right: 22px; transform: rotate(2deg); }
.visual-card:nth-child(3) { bottom: 22px; left: 56px; transform: rotate(-1deg); }
.visual-icon {
  display: grid;
  place-items: center;
  width: 34px;
  height: 34px;
  margin-bottom: 9px;
  border-radius: 8px;
  background: color-mix(in srgb, var(--accent) 11%, white);
  color: var(--accent);
  font-size: 15px;
  font-weight: 700;
}
.visual-card strong { display: block; font-size: 12px; }
.visual-card span { color: var(--muted); font-size: 10.5px; }
.upload-form { max-width: 780px; }
.dropzone {
  display: block;
  padding: 44px 22px;
  border: 2px dashed var(--line-strong);
  border-radius: 11px;
  background: #fcfcfd;
  text-align: center;
  cursor: pointer;
  transition: border-color 140ms ease, background-color 140ms ease;
}
.dropzone:hover {
  border-color: var(--accent);
  background: color-mix(in srgb, var(--accent) 4%, white);
}
.dropzone input[type="file"] {
  display: block;
  width: 100%;
  margin: 14px auto 0;
  font-size: 12px;
}
.dropzone-icon {
  display: grid;
  place-items: center;
  width: 48px;
  height: 48px;
  margin: 0 auto 12px;
  border-radius: 12px;
  background: color-mix(in srgb, var(--accent) 12%, white);
  color: var(--accent);
  font-size: 20px;
  font-weight: 700;
}
.dropzone strong { display: block; font-size: 15px; letter-spacing: -0.01em; }
.dropzone p { margin-top: 4px; color: var(--muted); font-size: 12.5px; }
.file-list { display: grid; gap: 0; }
.file-row {
  display: flex;
  align-items: center;
  gap: 12px;
  padding: 12px 0;
  border-bottom: 1px solid var(--line);
}
.file-row:last-child { border-bottom: 0; }
.file-icon {
  display: grid;
  place-items: center;
  width: 38px;
  height: 38px;
  flex-shrink: 0;
  border-radius: 8px;
  background: var(--soft);
  color: var(--accent);
  font-size: 11px;
  font-weight: 700;
  text-transform: uppercase;
}
.file-main { min-width: 0; flex: 1; }
.file-main strong {
  display: block;
  overflow: hidden;
  color: var(--ink);
  font-size: 13px;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.file-main span { color: var(--muted); font-size: 11.5px; }
.file-actions { flex-shrink: 0; }
.file-preview {
  display: grid;
  place-items: center;
  min-height: 190px;
  border: 1px solid var(--line);
  border-radius: 10px;
  background: var(--soft);
}
.file-preview-icon {
  display: grid;
  place-items: center;
  width: 74px;
  height: 74px;
  border-radius: 18px;
  background: var(--surface);
  color: var(--accent);
  font-size: 24px;
  font-weight: 700;
  box-shadow: var(--shadow);
}
.meta-list {
  display: grid;
  grid-template-columns: 120px 1fr;
  gap: 8px 12px;
  margin: 0;
  font-size: 12.5px;
}
.meta-list dt { color: var(--muted); }
.meta-list dd { margin: 0; word-break: break-all; }
.report-box {
  margin-top: 14px;
  padding: 12px;
  border: 1px solid var(--line);
  border-radius: 8px;
  background: var(--soft);
  font-size: 12.5px;
  line-height: 1.6;
}
.signal-list { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 7px; }
@media (max-width: 860px) {
  .drop-hero { grid-template-columns: 1fr; }
  .upload-visual { min-height: 240px; }
}
@media (max-width: 520px) {
  .visual-card:nth-child(2) { right: 8px; }
  .visual-card:nth-child(3) { left: 24px; }
  .file-row { align-items: flex-start; }
}
"""


HOME_PAGE = ui.page(
    title="PixVault · Simple file transfer",
    brand="PixVault",
    tagline="Private file transfer",
    nav=[("Home", "/"), ("Upload", "/upload"), ("Admin", "/admin")],
    active="/",
    accent="#0e7490",
    extra_css=UPLOAD_CSS,
    guide=GUIDE,
    body=ui.banner(
        "PixVault is a guided file-upload lab",
        "The service checks only the filename, not the content. Open the guide for a safe PHP upload simulation.",
    )
    + r"""
<div class="drop-hero">
  <div>
    <span class="pill pill-accent">Simple file delivery</span>
    <h1>Send a file without the back-and-forth.</h1>
    <p class="lead">
      Drop in a document or image and get a link you can share. PixVault is a demo
      service for practicing upload security; every file here is disposable.
    </p>
    <div style="display:flex;gap:9px;flex-wrap:wrap;margin-top:20px;">
      <a class="btn btn-primary" href="/upload">Upload a file</a>
      <a class="btn" href="/admin">File console</a>
    </div>
  </div>
  <div class="upload-visual" aria-hidden="true">
    <div class="visual-card"><div class="visual-icon">TXT</div><strong>project-notes.txt</strong><span>12 KB · just now</span></div>
    <div class="visual-card"><div class="visual-icon">IMG</div><strong>team-photo.jpg</strong><span>840 KB · 2 min ago</span></div>
    <div class="visual-card"><div class="visual-icon">PDF</div><strong>release-checklist.pdf</strong><span>2.1 MB · today</span></div>
  </div>
</div>

<div class="section">
  <div class="split">
    <section class="card">
      <div class="card-head"><h2>Recent files</h2><a class="btn btn-sm" href="/upload">Upload another</a></div>
      <div class="card-body">
        {% if files %}
        <div class="file-list">
          {% for file in files %}
          <div class="file-row">
            <span class="file-icon">{{ file['extension'] or '?' }}</span>
            <div class="file-main">
              <strong>{{ file['original'] }}</strong>
              <span>{{ file['size_label'] }} · stored as {{ file['name'] }}</span>
            </div>
            <div class="file-actions"><a class="btn btn-sm" href="/uploads/{{ file['name'] }}">Open</a></div>
          </div>
          {% endfor %}
        </div>
        {% else %}
        <div class="empty">No files have been uploaded yet.</div>
        {% endif %}
      </div>
    </section>

    <aside class="card card-pad">
      <h2 style="font-size:16px;letter-spacing:-0.02em;">How PixVault works</h2>
      <ol class="mission-steps" style="margin-top:12px;">
        <li>Choose a file from your device.</li>
        <li>Upload it to the shared training folder.</li>
        <li>Share the generated link.</li>
      </ol>
      <div class="alert" style="margin-top:16px;">
        <strong>Public by design</strong><br>
        Files are reachable from the link without signing in. The file console is also open.
      </div>
      <p class="muted small" style="margin-top:14px;">Max upload size: 16 MB. Accepted suffixes: txt, pdf, png, jpg, jpeg, gif.</p>
    </aside>
  </div>
</div>
""",
)


UPLOAD_PAGE = ui.page(
    title="Upload · PixVault",
    brand="PixVault",
    tagline="Private file transfer",
    nav=[("Home", "/"), ("Upload", "/upload"), ("Admin", "/admin")],
    active="/upload",
    accent="#0e7490",
    extra_css=UPLOAD_CSS,
    guide=GUIDE,
    body=ui.banner(
        "Upload validation is intentionally weak",
        "Only the final extension is checked. Read the lab guide before trying a disguised test file.",
    )
    + r"""
<div class="page-head">
  <div>
    <span class="pill pill-accent">New upload</span>
    <h1>Upload a file</h1>
    <p class="lead">Choose a file, send it to the shared folder, and get a public link.</p>
  </div>
  <a class="btn" href="/">Back home</a>
</div>

{% if error %}
<div class="alert alert-danger" style="max-width:780px;margin-bottom:18px;">{{ error }}</div>
{% endif %}

<section class="card upload-form">
  <div class="card-body">
    <form method="post" action="/upload" enctype="multipart/form-data">
      <label class="dropzone" for="file">
        <span class="dropzone-icon">↑</span>
        <strong>Choose a file to upload</strong>
        <p>Drop it here or browse from your device.</p>
        <input id="file" name="file" type="file" accept=".txt,.pdf,.png,.jpg,.jpeg,.gif" required>
      </label>
      <div style="display:flex;align-items:center;justify-content:space-between;gap:12px;flex-wrap:wrap;margin-top:18px;">
        <span class="muted small">Max size 16 MB · accepted suffixes: txt, pdf, png, jpg, jpeg, gif</span>
        <button class="btn btn-primary" type="submit">Upload file</button>
      </div>
    </form>
  </div>
</section>

<p class="muted small" style="margin-top:14px;">
  Uploaded files are stored in the lab container and can be removed with Reset lab data in the guide.
</p>
""",
)


SUCCESS_PAGE = ui.page(
    title="Upload complete · PixVault",
    brand="PixVault",
    tagline="Private file transfer",
    nav=[("Home", "/"), ("Upload", "/upload"), ("Admin", "/admin")],
    active="/upload",
    accent="#0e7490",
    extra_css=UPLOAD_CSS,
    guide=GUIDE,
    body=ui.banner(
        "The upload was accepted",
        "Check the validation report, then compare it with the secure pattern in the guide.",
    )
    + r"""
<div class="page-head">
  <div>
    <span class="pill pill-success">Upload accepted</span>
    <h1>Your file is ready</h1>
    <p class="lead">The file was stored in the shared training folder and is available by direct link.</p>
  </div>
  <a class="btn" href="/upload">Upload another</a>
</div>

<div class="split">
  <section class="card card-pad">
    <div class="file-preview">
      <div class="file-preview-icon">{{ extension or '?' }}</div>
    </div>
    <dl class="meta-list" style="margin-top:18px;">
      <dt>Original name</dt><dd>{{ original }}</dd>
      <dt>Stored name</dt><dd class="mono">{{ filename }}</dd>
      <dt>Size</dt><dd>{{ size_label }}</dd>
      <dt>Link</dt><dd><a href="/uploads/{{ filename }}">/uploads/{{ filename }}</a></dd>
    </dl>
    <div style="display:flex;gap:8px;flex-wrap:wrap;margin-top:18px;">
      <a class="btn btn-primary" href="/uploads/{{ filename }}">Open file</a>
      <a class="btn" href="/admin">View file console</a>
    </div>
  </section>

  <aside class="card card-pad">
    <span class="pill {% if risk %}pill-warn{% else %}pill-success{% endif %}">
      {% if risk %}Simulated risk detected{% else %}No signature detected{% endif %}
    </span>
    <h2 style="margin:10px 0 8px;font-size:17px;letter-spacing:-0.02em;">Validation report</h2>
    <p class="muted small">{{ simulation }}</p>
    <div class="report-box">
      <strong>Server checks</strong><br>
      Extension allowlist: <span class="pill pill-success">passed</span><br>
      Content inspection: <span class="pill pill-danger">not enforced</span><br>
      Execution disabled: <span class="pill pill-success">yes, simulation only</span>
    </div>
    {% if signals or double_extension %}
    <div class="alert alert-warn" style="margin-top:12px;">
      <strong>Signals found</strong>
      <div class="signal-list">
        {% for signal in signals %}<span class="pill pill-warn">{{ signal }}</span>{% endfor %}
        {% if double_extension %}<span class="pill pill-warn">double extension</span>{% endif %}
      </div>
    </div>
    {% endif %}
    <p class="muted small" style="margin-top:12px;">PixVault stores files as static content. It never runs uploaded code, even when the report identifies code.</p>
  </aside>
</div>
""",
)


ADMIN_PAGE = ui.page(
    title="File console · PixVault",
    brand="PixVault",
    tagline="Private file transfer",
    nav=[("Home", "/"), ("Upload", "/upload"), ("Admin", "/admin")],
    active="/admin",
    accent="#0e7490",
    extra_css=UPLOAD_CSS,
    guide=GUIDE,
    body=ui.banner(
        "The file console is unprotected",
        "This page lists the upload directory without a login. That is a separate access-control failure.",
    )
    + r"""
<div class="page-head">
  <div>
    <span class="pill pill-danger">Unprotected view</span>
    <h1>File console</h1>
    <p class="lead">Every file in the shared training folder, including its stored name and size.</p>
  </div>
  <a class="btn" href="/upload">Upload a file</a>
</div>

<section class="card">
  <div class="card-head">
    <h2>Stored files</h2>
    <span class="pill">{{ files|length }} file{% if files|length != 1 %}s{% endif %}</span>
  </div>
  {% if files %}
  <div class="table-wrap">
    <table>
      <thead><tr><th>Type</th><th>Stored name</th><th>Size</th><th>Content signals</th><th></th></tr></thead>
      <tbody>
        {% for file in files %}
        <tr>
          <td><span class="file-icon" style="width:30px;height:30px;font-size:9px;">{{ file['extension'] or '?' }}</span></td>
          <td class="mono small">{{ file['name'] }}</td>
          <td class="muted">{{ file['size_label'] }}</td>
          <td>
            {% if file['signals'] %}
              <span class="pill pill-warn">{{ file['signals']|join(', ') }}</span>
            {% else %}
              <span class="muted small">none detected</span>
            {% endif %}
          </td>
          <td><a class="small" href="/uploads/{{ file['name'] }}">Open</a></td>
        </tr>
        {% endfor %}
      </tbody>
    </table>
  </div>
  {% else %}
  <div class="empty">The upload folder is empty.</div>
  {% endif %}
</section>

<p class="muted small" style="margin-top:14px;">
  A real deployment would require authentication, authorization, content scanning, and a storage service outside the web root.
</p>
""",
)
