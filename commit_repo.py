"""
ui.py — Gradio UI (Gradio 6.x compatible)
Pure white background + black text.
No blinking/flicker: disables animations/transitions + hides progress overlays + throttles streaming updates.
"""

import time
import re
import gradio as gr
from agents import AgentOrchestrator, AgentUISelfDeployer, DecommissionAgent
from llm_router import get_model_choices, DEFAULT_MODEL_LABEL

# ─── CSS — all white, black text, NO animations/transitions ───────────────────

CSS = r"""
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@400;600&display=swap');

/* Hard stop on any UI "blinking" from transitions / animations */
*, *::before, *::after {
  animation: none !important;
  transition: none !important;
}

/* Base */
body,
.gradio-container,
.gradio-container * {
  font-family: 'Inter', sans-serif !important;
  background-color: #ffffff !important;
  color: #000000 !important;
}

/* Container */
.gradio-container {
  background: #ffffff !important;
  min-height: 100vh;
}

/* Remove/neutralize common loading/progress visuals (names vary by Gradio builds) */
[class*="spinner"],
[class*="loading"],
[class*="progress"],
[class*="pulse"],
[class*="skeleton"] {
  animation: none !important;
  transition: none !important;
}

/* Header */
.mas-header{
  background:#ffffff !important;
  border:1px solid #e5e7eb !important;
  border-radius:16px;
  padding:2rem 2.5rem 1.6rem;
  margin-bottom:1.5rem;
  text-align:center;
  box-shadow:0 1px 6px rgba(0,0,0,0.06);
}
.mas-header h1{
  font-size:2rem !important;
  font-weight:800 !important;
  color:#000000 !important;
  letter-spacing:-0.5px;
  margin-bottom:0.35rem;
}
.mas-header p{
  font-size:0.9rem !important;
  color:#000000 !important;
  font-family:'JetBrains Mono', monospace !important;
  opacity:0.8;
}
.mas-pipeline{display:flex;gap:6px;flex-wrap:wrap;justify-content:center;margin-top:1rem;}
.mas-pipeline .step{
  background:#ffffff !important;
  border:1px solid #e5e7eb !important;
  border-radius:20px;
  padding:4px 13px;
  font-size:0.72rem;
  font-family:'JetBrains Mono', monospace !important;
  color:#000000 !important;
}
.mas-pipeline .arr{
  color:#000000 !important;
  font-size:1rem;
  line-height:26px;
  opacity:0.35;
}

/* Tabs */
.tab-nav{border-bottom:2px solid #e5e7eb !important;background:#ffffff !important;}
.tab-nav button{
  color:#000000 !important;
  font-weight:600 !important;
  padding:0.6rem 1.2rem !important;
  border-bottom:2px solid transparent !important;
  background:#ffffff !important;
  margin-bottom:-2px !important;
  opacity:0.7;
}
.tab-nav button.selected{
  color:#000000 !important;
  border-bottom:2px solid #000000 !important;
  font-weight:800 !important;
  opacity:1;
}

/* Labels */
label, .block > label span, .gr-form label span{
  color:#000000 !important;
  font-size:0.78rem !important;
  font-weight:800 !important;
  text-transform:uppercase !important;
  letter-spacing:0.6px !important;
  opacity:0.75;
}

/* Inputs */
input[type=text], input[type=search], textarea, .wrap input{
  background:#ffffff !important;
  border:1.5px solid #d1d5db !important;
  border-radius:8px !important;
  color:#000000 !important;
  font-size:0.93rem !important;
  padding:0.7rem 0.9rem !important;
}
input[type=text]:focus, textarea:focus{
  border-color:#000000 !important;
  box-shadow:none !important;
  outline:none !important;
}

/* Buttons */
button, button.primary, .primary button, button.secondary, .secondary button{
  background:#ffffff !important;
  border:1.5px solid #000000 !important;
  border-radius:8px !important;
  color:#000000 !important;
  font-weight:800 !important;
  box-shadow:none !important;
}

/* Info box */
.mas-info-box{
  background:#ffffff !important;
  border:1px solid #e5e7eb !important;
  border-radius:10px;
  padding:0.7rem 1rem;
  font-size:0.82rem;
  color:#000000 !important;
  margin-bottom:0.8rem;
  font-family:'JetBrains Mono', monospace !important;
}

/* Logs - enforce mono, stable */
.log-box textarea, .decom-log textarea{
  background:#ffffff !important;
  border:1.5px solid #d1d5db !important;
  border-radius:10px !important;
  color:#000000 !important;
  font-family:'JetBrains Mono', monospace !important;
  font-size:0.78rem !important;
  line-height:1.75 !important;
  caret-color: transparent !important; /* prevents caret blink in non-interactive logs */
  overflow-anchor: none !important;
}

/* Code editor (CodeMirror) */
.cm-editor, .cm-scroller, .cm-content, .cm-gutters{
  background:#ffffff !important;
  color:#000000 !important;
  border:none !important;
}
.cm-gutters{border-right:1px solid #e5e7eb !important;}

/* URL boxes */
.url-box input, .app-name-box input{
  background:#ffffff !important;
  border:1.5px solid #d1d5db !important;
  border-radius:8px !important;
  color:#000000 !important;
  font-family:'JetBrains Mono', monospace !important;
  font-size:0.82rem !important;
  font-weight:600 !important;
}

/* Repo list */
.repo-list-wrap{
  background:#ffffff !important;
  border:1.5px solid #e5e7eb !important;
  border-radius:10px !important;
  padding:1rem !important;
  min-height:120px;
  max-height:360px;
  overflow-y:auto;
}
.repo-item{
  display:flex;align-items:center;gap:10px;
  padding:8px 10px;border-radius:8px;
  border:1px solid #e5e7eb;margin-bottom:6px;
  background:#ffffff !important;
}
.repo-item .repo-name{
  font-weight:700;font-size:0.85rem;
  color:#000000 !important;flex:1;
  font-family:'JetBrains Mono', monospace;
}
.repo-item a{
  font-size:0.73rem;padding:2px 8px;border-radius:12px;
  text-decoration:none;font-weight:700;
  background:#ffffff !important;color:#000000 !important;
  border:1px solid #000000 !important;
}
.repo-select-btn{
  font-size:0.72rem;padding:2px 10px;border-radius:12px;
  background:#ffffff !important;color:#000000 !important;
  border:1px solid #000000 !important;
  font-weight:800;
}

/* Markdown */
.gr-prose, .gr-prose *, .gr-markdown, .gr-markdown *{color:#000000 !important;}
"""

HEADER_HTML = """
<div class="mas-header">
  <h1>⚡ Multi-Agent Dev System</h1>
  <p>Automated code → review → test → deploy pipeline</p>
  <div class="mas-pipeline">
    <span class="step">🤖 Coding</span>
    <span class="arr">→</span>
    <span class="step">🔍 Review</span>
    <span class="arr">→</span>
    <span class="step">📦 GitHub</span>
    <span class="arr">→</span>
    <span class="step">🧪 Testing</span>
    <span class="arr">→</span>
    <span class="step">🚀 Deploy</span>
  </div>
</div>
"""

EXAMPLES = [
    ["Build a calculator with add, subtract, multiply, divide"],
    ["Create a text word counter and character frequency analyzer"],
    ["Build a temperature converter between Celsius, Fahrenheit, and Kelvin"],
    ["Create a BMI calculator with health category label"],
    ["Build a password strength checker with score and tips"],
    ["Create a Roman numeral converter decimal to Roman and back"],
    ["Build a tip calculator that splits the bill among N people"],
]


def _make_link_html(url: str, label: str) -> str:
    if not url:
        return ""
    return f'<a href="{url}" target="_blank" rel="noopener" style="color:#000000;font-weight:800;text-decoration:underline;">{label}</a>'


def _make_repo_list_html(repos: list) -> str:
    if not repos:
        return '<p style="color:#000000;font-size:0.85rem;padding:1rem;opacity:0.7;">No deployed apps found.</p>'
    rows = []
    for r in repos:
        name = r["name"]
        hf_url = r.get("hf_url") or ""
        gh_url = r.get("gh_url") or ""
        hf_link = (f'<a href="{hf_url}" target="_blank">🤗 HF Space</a>' if hf_url else "")
        gh_link = (f'<a href="{gh_url}" target="_blank">📦 GitHub</a>' if gh_url else "")
        rows.append(f"""
<div class="repo-item" onclick="document.getElementById('decom-input').value='{name}'">
  <span class="repo-name">{name}</span>
  <div class="repo-links">{hf_link}{gh_link}</div>
  <span class="repo-select-btn" title="Click to select for decommission">Select</span>
</div>""")
    return '<div class="repo-list-wrap">' + "".join(rows) + "</div>"


def build_ui():
    orchestrator = AgentOrchestrator()
    self_deployer = AgentUISelfDeployer()
    decommissioner = DecommissionAgent()

    raw_choices = get_model_choices()
    valid_models = [m for m in raw_choices if not m.startswith("──")]

    def on_model_change(label: str) -> str:
        if "(HuggingFace)" in label:
            return "HuggingFace Router — no hard daily limit. Needs HF_TOKEN."
        if "(Groq)" in label:
            return "Groq — ultra-fast. Needs GROQ_API_KEY."
        return ""

    # ---- NO-BLINK THROTTLE SETTINGS ----
    # Reduce UI re-render frequency to avoid log/code flicker.
    MIN_UI_UPDATE_SECS = 0.18

    # ── Tab 1: pipeline ───────────────────────────────────────────
    def run_pipeline(prompt: str, model_label: str):
        if not prompt.strip():
            yield "⚠️  Please enter a prompt.", "", "", "", "", ""
            return

        log_text = code_out = app_name_out = gh_url = dep_url = link_html = ""
        last_emit = 0.0
        pending = None

        for log_text, status in orchestrator.run(prompt, model_label=model_label):
            if isinstance(status, dict):
                # Update outputs only when present (prevents unnecessary re-render churn)
                new_code = status.get("final_code", code_out)
                new_app = status.get("app_name", app_name_out)
                new_gh = status.get("github_url", gh_url)
                new_dep = status.get("deploy_url", dep_url)

                code_changed = (new_code != code_out)
                url_changed = (new_gh != gh_url) or (new_dep != dep_url) or (new_app != app_name_out)

                code_out, app_name_out, gh_url, dep_url = new_code, new_app, new_gh, new_dep

                parts = []
                if gh_url:
                    parts.append(_make_link_html(gh_url, "📦 View on GitHub"))
                if dep_url:
                    parts.append(_make_link_html(dep_url, "🌐 Open Live App"))
                link_html = "&nbsp;&nbsp;|&nbsp;&nbsp;".join(parts) if parts else ""

            # Throttle UI updates (prevents blinking)
            now = time.time()
            pending = (log_text, code_out, app_name_out, gh_url, dep_url, link_html)

            # Emit if enough time passed OR important change occurred
            if (now - last_emit) >= MIN_UI_UPDATE_SECS:
                yield pending
                last_emit = now
                pending = None

        # Final emit (ensure last state is shown)
        if pending:
            yield pending

    # ── Tab 2: decommission ───────────────────────────────────────
    def load_repos():
        repos = decommissioner.list_deployed()
        return _make_repo_list_html(repos)

    def run_decommission(app_name_input: str):
        app_name = app_name_input.strip()
        if not app_name:
            yield "⚠️  Please enter or select an app name.", ""
            return

        logs = []
        hf_slug = ""
        last_emit = 0.0
        pending = None

        for msg in decommissioner.decommission(app_name):
            logs.append(f"[{time.strftime('%H:%M:%S')}] {msg}")
            m = re.search(r"https://huggingface\.co/spaces/\S+", msg)
            if m:
                hf_slug = m.group().rstrip(".")

            now = time.time()
            pending = ("\n".join(logs), hf_slug)

            # throttle to prevent flicker
            if (now - last_emit) >= MIN_UI_UPDATE_SECS:
                yield pending
                last_emit = now
                pending = None

        if pending:
            yield pending

    # ── Tab 3: self-deploy ────────────────────────────────────────
    def run_self_deploy():
        logs = []

        def emit(msg):
            logs.append(f"[{time.strftime('%H:%M:%S')}] {msg}")

        emit("🚀 Starting self-deploy …")
        yield "\n".join(logs), ""

        result = self_deployer.deploy_ui(log_fn=emit)
        yield "\n".join(logs), result.get("space_url", result.get("error", ""))

    # ── Build layout ──────────────────────────────────────────────
    with gr.Blocks(title="Multi-Agent Dev System") as demo:
        gr.HTML(HEADER_HTML)

        with gr.Tabs():
            # TAB 1 — Run Pipeline
            with gr.Tab("⚡ Run Pipeline"):
                with gr.Row():
                    with gr.Column(scale=3):
                        model_dd = gr.Dropdown(
                            choices=valid_models,
                            value=DEFAULT_MODEL_LABEL,
                            label="🧠 Select LLM Model",
                            info="Groq = fastest | HuggingFace = no daily limit",
                        )
                    with gr.Column(scale=5):
                        model_info_box = gr.Textbox(
                            value=on_model_change(DEFAULT_MODEL_LABEL),
                            label="Provider Info",
                            interactive=False,
                            lines=1,
                        )

                model_dd.change(
                    fn=on_model_change,
                    inputs=[model_dd],
                    outputs=[model_info_box],
                    show_progress="hidden",
                )

                gr.HTML("""<div class="mas-info-box">
<strong>Groq models</strong> require <code>GROQ_API_KEY</code> in .env &nbsp;|&nbsp;
<strong>HuggingFace models</strong> use your existing <code>HF_TOKEN</code> &nbsp;|&nbsp;
<strong>Auto-fallback:</strong> Groq rate-limit → retries on HF automatically
</div>""")

                prompt_box = gr.Textbox(
                    placeholder="Describe the app you want built …\n"
                                "e.g. 'Build a calculator with add, subtract, multiply, divide'",
                    label="🎯 Your App Prompt",
                    lines=3,
                )

                with gr.Row():
                    run_btn = gr.Button("⚡ Launch Agents", variant="primary", scale=2)
                    clear_btn = gr.Button("🗑  Clear", variant="secondary", scale=1)

                gr.Examples(examples=EXAMPLES, inputs=[prompt_box], label="💡 Example Prompts")

                app_name_display = gr.Textbox(
                    label="🏷️ Generated App Name",
                    interactive=False,
                    placeholder="Auto-generated after launch …",
                    elem_classes=["app-name-box"],
                )

                with gr.Row():
                    log_out = gr.Textbox(
                        label="📡 Live Agent Logs",
                        lines=28,
                        interactive=False,
                        elem_classes=["log-box"],
                    )
                    code_out = gr.Code(
                        label="💻 Generated Code",
                        language="python",
                        lines=28,
                        interactive=False,
                    )

                with gr.Row():
                    gh_url_box = gr.Textbox(
                        label="📦 GitHub URL",
                        interactive=False,
                        placeholder="Appears after push …",
                        elem_classes=["url-box"],
                    )
                    dep_url_box = gr.Textbox(
                        label="🌐 Live App URL (HF Spaces)",
                        interactive=False,
                        placeholder="Appears after deployment …",
                        elem_classes=["url-box"],
                    )

                links_html = gr.HTML(value="")

                run_btn.click(
                    fn=run_pipeline,
                    inputs=[prompt_box, model_dd],
                    outputs=[log_out, code_out, app_name_display, gh_url_box, dep_url_box, links_html],
                    show_progress="hidden",
                    scroll_to_output=False,
                )

                clear_btn.click(
                    fn=lambda: ("", "", "", "", "", ""),
                    outputs=[log_out, code_out, app_name_display, gh_url_box, dep_url_box, links_html],
                    show_progress="hidden",
                    scroll_to_output=False,
                )

            # TAB 2 — Decommission
            with gr.Tab("🗑️  Decommission App"):
                gr.Markdown("""
## Decommission a deployed app

This deletes the HuggingFace Space and removes the GitHub folder for the selected app.

Click **Refresh** to load your apps, then click **Select** next to one (or type the name) and press **Decommission**.
                """)

                with gr.Row():
                    refresh_btn = gr.Button("🔄 Refresh Live Apps", variant="secondary", scale=1)

                repo_list_html = gr.HTML(
                    value='<p style="color:#000000;font-size:0.85rem;padding:0.5rem;opacity:0.7;">Click Refresh to load your deployed apps.</p>'
                )

                app_name_input = gr.Textbox(
                    placeholder="e.g. calculator-app  (or click Select above)",
                    label="🏷️  App Name to Decommission",
                    elem_id="decom-input",
                    lines=1,
                )

                with gr.Row():
                    decom_btn = gr.Button("🗑️  Decommission This App", variant="primary", scale=2)
                    decom_clear = gr.Button("Clear", variant="secondary", scale=1)

                with gr.Row():
                    decom_log = gr.Textbox(
                        label="📡 Decommission Logs",
                        lines=14,
                        interactive=False,
                        elem_classes=["decom-log"],
                    )
                    decom_url = gr.Textbox(
                        label="🔗 Space that was deleted",
                        interactive=False,
                        placeholder="Appears during decommission …",
                        elem_classes=["url-box"],
                    )

                refresh_btn.click(
                    fn=load_repos,
                    outputs=[repo_list_html],
                    show_progress="hidden",
                    scroll_to_output=False,
                )
                decom_btn.click(
                    fn=run_decommission,
                    inputs=[app_name_input],
                    outputs=[decom_log, decom_url],
                    show_progress="hidden",
                    scroll_to_output=False,
                )
                decom_clear.click(
                    fn=lambda: ("", ""),
                    outputs=[decom_log, decom_url],
                    show_progress="hidden",
                    scroll_to_output=False,
                )

            # TAB 3 — Deploy Agent UI
            with gr.Tab("🛸 Deploy Agent UI to Gradio"):
                gr.Markdown("""
## Deploy this dashboard to HuggingFace Spaces

One click uploads `agents.py`, `ui.py`, `llm_router.py` to a new Space.

After deployment, add Space **Secrets** (Settings → Variables and secrets) and restart.
                """)

                deploy_ui_btn = gr.Button(
                    "🛸 Deploy Agent Dashboard to HuggingFace Spaces",
                    variant="primary",
                )

                with gr.Row():
                    self_log = gr.Textbox(
                        label="📡 Deploy Logs",
                        lines=12,
                        interactive=False,
                        elem_classes=["log-box"],
                    )
                    self_url = gr.Textbox(
                        label="🌐 Agent UI Space URL",
                        interactive=False,
                        placeholder="Will appear after upload …",
                        elem_classes=["url-box"],
                    )

                deploy_ui_btn.click(
                    fn=run_self_deploy,
                    outputs=[self_log, self_url],
                    show_progress="hidden",
                    scroll_to_output=False,
                )

    return demo, CSS