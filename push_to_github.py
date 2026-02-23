"""
push_to_github.py
─────────────────
Pushes ALL multi_agent_system source files to a new GitHub repo
called "multi_agent_system" using only the GitHub REST API.
No git installation required.

Usage:
    python push_to_github.py

Reads GITHUB_TOKEN and GITHUB_USERNAME from .env automatically.
"""

import os, base64, time, requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

TOKEN    = os.getenv("GITHUB_TOKEN", "")
USERNAME = os.getenv("GITHUB_USERNAME", "")
REPO     = "multi_agent_system"

if not TOKEN or not USERNAME:
    print("❌  GITHUB_TOKEN and GITHUB_USERNAME must be set in .env")
    raise SystemExit(1)

HEADERS = {
    "Authorization": f"token {TOKEN}",
    "Accept":        "application/vnd.github+json",
}

# ── Step 1: Create the repo ───────────────────────────────────────
print(f"\n📦 Creating repo '{REPO}' for {USERNAME} …")
r = requests.post(
    "https://api.github.com/user/repos",
    headers=HEADERS,
    json={
        "name":        REPO,
        "private":     False,
        "auto_init":   True,
        "description": "⚡ Multi-Agent Code → Review → Test → Deploy system",
    },
)
if r.status_code in (200, 201):
    print(f"✅  Repo created: {r.json().get('html_url')}")
elif r.status_code == 422:
    print(f"ℹ️   Repo already exists — will update files in place.")
else:
    print(f"⚠️   Repo create returned {r.status_code}: {r.text[:200]}")

time.sleep(3)  # let GitHub initialise the repo

# ── Step 2: Upload files ──────────────────────────────────────────
FILES = [
    "agents.py",
    "llm_router.py",
    "ui.py",
    "run.py",
    "requirements.txt",
    ".env.template",
    "README.md",
    "push_to_github.py",   # include this script too
]

BASE_URL = f"https://api.github.com/repos/{USERNAME}/{REPO}/contents"
base_dir = Path(__file__).parent

print(f"\n⬆️   Uploading {len(FILES)} files …\n")
all_ok = True
for fname in FILES:
    fpath = base_dir / fname
    if not fpath.exists():
        print(f"  ⚠️   {fname} — not found, skipping")
        continue

    content_b64 = base64.b64encode(fpath.read_bytes()).decode()

    # Check if file already exists (need SHA to update)
    existing = requests.get(f"{BASE_URL}/{fname}", headers=HEADERS).json()
    body = {
        "message": f"feat: add {fname}",
        "content": content_b64,
    }
    if "sha" in existing:
        body["sha"]     = existing["sha"]
        body["message"] = f"chore: update {fname}"

    resp = requests.put(f"{BASE_URL}/{fname}", headers=HEADERS, json=body)
    if resp.status_code in (200, 201):
        print(f"  ✅  {fname}")
    else:
        print(f"  ❌  {fname} — {resp.status_code}: {resp.text[:120]}")
        all_ok = False

# ── Done ──────────────────────────────────────────────────────────
print()
if all_ok:
    print(f"🎉  All files pushed!")
else:
    print(f"⚠️   Some files failed — check errors above.")
print(f"🔗  https://github.com/{USERNAME}/{REPO}\n")
