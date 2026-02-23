"""
run.py — Entry point for the Multi-Agent Coding System (Gradio 6.x)

Usage:
    python run.py
    python run.py --share          # public Gradio link
    python run.py --port 7861
    python run.py --skip-check
"""

import argparse, os, subprocess, sys
os.environ.setdefault("GIT_PYTHON_REFRESH", "quiet")
from dotenv import load_dotenv
load_dotenv()

BANNER = """
╔══════════════════════════════════════════════╗
║   ⚡  Multi-Agent Coding System              ║
║   Groq + HuggingFace LLMs  |  Free tier     ║
╚══════════════════════════════════════════════╝
"""

def check_git():
    try:
        r = subprocess.run(["git","--version"], capture_output=True, text=True, timeout=5)
        if r.returncode == 0:
            print(f"✅  {r.stdout.strip()}"); return
    except Exception:
        pass
    print("⚠️   git not on PATH — GitHub will use REST API fallback (still works).")

def check_env():
    must_have = {
        "GITHUB_TOKEN":    "https://github.com/settings/tokens  (repo, workflow scopes)",
        "GITHUB_USERNAME": "Your GitHub username",
        "HF_TOKEN":        "https://huggingface.co/settings/tokens  (write access)",
        "HF_USERNAME":     "Your HuggingFace username",
    }
    optional = {
        "GROQ_API_KEY": "https://console.groq.com  (free — needed for Groq models)",
    }
    missing = [(k,h) for k,h in must_have.items() if not os.getenv(k)]
    if missing:
        print("\n❌  Missing required values in .env:\n")
        for k,h in missing:
            print(f"   {k}\n      → {h}\n")
        sys.exit(1)
    print("✅  Required env vars found.")
    if not os.getenv("GROQ_API_KEY"):
        print("ℹ️   GROQ_API_KEY not set — Groq models will fail, use HuggingFace models instead.")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port",       type=int, default=7860)
    parser.add_argument("--share",      action="store_true")
    parser.add_argument("--skip-check", action="store_true")
    args = parser.parse_args()

    print(BANNER)
    check_git()
    if not args.skip_check:
        check_env()

    print(f"\n🌐  http://localhost:{args.port}   (CTRL+C to stop)\n")

    from ui import build_ui
    demo, css = build_ui()
    demo.launch(server_name="0.0.0.0", server_port=args.port,
                share=args.share, show_error=True, css=css)

if __name__ == "__main__":
    main()
