# ⚡ Multi-Agent Coding System

Automated pipeline: **Code → Review → GitHub → Test → Deploy**  
Supports **Groq** (ultra-fast) and **HuggingFace** (no daily limit) LLMs — both free.

---

## File Structure

```
multi_agent_system/
├── agents.py          # All 6 agents + orchestrator
├── llm_router.py      # Groq + HuggingFace LLM router with auto-fallback
├── ui.py              # Gradio 3-tab dashboard
├── run.py             # Entry point
├── requirements.txt
├── .env.template      # Copy to .env
└── README.md
```

---

## Part 1 — Local Setup & Run

### Step 1 · Get Free API Keys

| Key | Where | Required? |
|-----|-------|-----------|
| `GROQ_API_KEY` | https://console.groq.com → API Keys | Optional (for Groq models) |
| `GITHUB_TOKEN` | https://github.com/settings/tokens → classic, scopes: **repo + workflow** | ✅ |
| `GITHUB_USERNAME` | Your GitHub handle | ✅ |
| `HF_TOKEN` | https://huggingface.co/settings/tokens → **write** role | ✅ |
| `HF_USERNAME` | Your HuggingFace handle | ✅ |

> **No Groq key?** — Just select any HuggingFace model in the UI dropdown.  
> The `HF_TOKEN` you already need for deployment doubles as the LLM key.

### Step 2 · Create GitHub repo

Go to https://github.com/new  
Name: `agent-generated-apps` → ✅ Add a README → Create

### Step 3 · Install dependencies

```bash
# Activate your venv first!
source venv/bin/activate        # Windows: venv\Scripts\activate

pip install -r requirements.txt
```

### Step 4 · Configure .env

```bash
cp .env.template .env
# Edit .env with your actual values
```

### Step 5 · Run

```bash
python run.py
# Open http://localhost:7860
```

### Step 6 · Use the UI

**Tab 1 — ⚡ Run Pipeline**
1. Pick a model from the dropdown:
   - `llama-3.3-70b (Groq)` — fastest, needs `GROQ_API_KEY`
   - `Llama-3.3-70B (HuggingFace)` — free, needs only `HF_TOKEN`
   - `Mistral-7B (HuggingFace)` — lighter, good for simple apps
2. Type a prompt → click **⚡ Launch Agents**
3. Watch live logs → get GitHub URL + Live App URL

**Tab 2 — 🗑️ Decommission App**  
Enter the app slug → delete HF Space + GitHub folder

**Tab 3 — 🛸 Deploy Agent UI**  
Host this entire dashboard on your own HF Space

---

## Part 2 — Push the Framework Itself to GitHub

Follow these steps to push the `multi_agent_system` source code to a repo named **`multi_agent_system`** on your GitHub.

### Option A — Using Git (if installed)

```bash
# 1. Navigate into the project folder
cd path/to/multi_agent_system

# 2. Initialize git
git init

# 3. Add all files
git add .

# 4. First commit
git commit -m "feat: initial multi-agent coding system"

# 5. Create the repo on GitHub via the API (one-liner)
curl -X POST https://api.github.com/user/repos \
  -H "Authorization: token YOUR_GITHUB_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"name":"multi_agent_system","private":false,"description":"Multi-Agent Code/Review/Test/Deploy system"}'

# 6. Add the remote and push
git remote add origin https://github.com/YOUR_USERNAME/multi_agent_system.git
git branch -M main
git push -u origin main
```

Replace `YOUR_GITHUB_TOKEN` and `YOUR_USERNAME` with your actual values.

### Option B — Using the GitHub website (no git needed)

1. Go to https://github.com/new
2. Name: `multi_agent_system` → Create repository
3. On the repo page click **"uploading an existing file"**
4. Drag and drop all 6 files:
   - `agents.py`
   - `llm_router.py`
   - `ui.py`
   - `run.py`
   - `requirements.txt`
   - `.env.template`  ← **do NOT upload `.env`** (it has secrets)
5. Commit message: `feat: initial multi-agent coding system`
6. Click **Commit changes**

### Option C — Using Python (fully automated, no git)

Create a file called `push_to_github.py` in the same folder and run it:

```python
"""
push_to_github.py
Pushes all multi_agent_system source files to a new GitHub repo via REST API.
Run once:  python push_to_github.py
"""
import os, base64, requests
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

TOKEN    = os.getenv("GITHUB_TOKEN")
USERNAME = os.getenv("GITHUB_USERNAME")
REPO     = "multi_agent_system"

headers = {"Authorization": f"token {TOKEN}", "Accept": "application/vnd.github+json"}

# 1. Create the repo
r = requests.post("https://api.github.com/user/repos", headers=headers,
    json={"name": REPO, "private": False, "auto_init": True,
          "description": "Multi-Agent Code/Review/Test/Deploy system"})
print(f"Repo: {r.status_code} — {r.json().get('html_url', r.text[:100])}")

import time; time.sleep(3)  # wait for GitHub to initialize

# 2. Upload each file
FILES = ["agents.py", "llm_router.py", "ui.py", "run.py",
         "requirements.txt", ".env.template", "README.md"]

base_url = f"https://api.github.com/repos/{USERNAME}/{REPO}/contents"
for fname in FILES:
    path = Path(__file__).parent / fname
    if not path.exists():
        print(f"  ⚠️  {fname} not found — skipping"); continue
    content = base64.b64encode(path.read_bytes()).decode()
    # Check if file already exists
    existing = requests.get(f"{base_url}/{fname}", headers=headers).json()
    body = {"message": f"feat: add {fname}", "content": content}
    if "sha" in existing:
        body["sha"] = existing["sha"]
    resp = requests.put(f"{base_url}/{fname}", headers=headers, json=body)
    status = "✅" if resp.status_code in (200, 201) else "❌"
    print(f"  {status} {fname} — {resp.status_code}")

print(f"\n🎉 Done! https://github.com/{USERNAME}/{REPO}")
```

```bash
python push_to_github.py
```

---

## LLM Models Reference

### Groq Models (need GROQ_API_KEY)

| UI Label | Model ID | Best for |
|----------|----------|----------|
| llama-3.3-70b (Groq) | llama-3.3-70b-versatile | Best quality, fast |
| llama-3.1-8b fast (Groq) | llama-3.1-8b-instant | Speed, simple apps |
| mixtral-8x7b (Groq) | mixtral-8x7b-32768 | Longer context |
| gemma2-9b (Groq) | gemma2-9b-it | Lightweight |

### HuggingFace Models (need only HF_TOKEN)

| UI Label | Model ID | Best for |
|----------|----------|----------|
| Llama-3.3-70B (HuggingFace) | meta-llama/Llama-3.3-70B-Instruct | Best quality |
| Llama-3-8B (HuggingFace) | meta-llama/Meta-Llama-3-8B-Instruct | Fast, lightweight |
| Mistral-7B (HuggingFace) | mistralai/Mistral-7B-Instruct-v0.3 | Reliable, balanced |
| Zephyr-7B (HuggingFace) | HuggingFaceH4/zephyr-7b-beta | Creative tasks |
| Llama-3.2-3B (HuggingFace) | meta-llama/Llama-3.2-3B-Instruct | Minimal resources |

### Auto-fallback

If Groq returns a `429 rate limit` error mid-pipeline, the router **automatically retries on HuggingFace** `Llama-3.3-70B` without any manual intervention.

---

## Troubleshooting

| Error | Fix |
|-------|-----|
| `No module named pytest` | `python -m pip install pytest` in your active venv |
| `groq.AuthenticationError` | Check `GROQ_API_KEY` in `.env` — or switch to a HF model |
| `HuggingFace 503` | Model is loading, wait 20–60s and retry |
| `HuggingFace 401` | `HF_TOKEN` missing or expired |
| GitHub push fails | Token needs `repo` scope; check `GITHUB_USERNAME` |
| HF deploy fails | Token needs `write` role |
| Port 7860 busy | `python run.py --port 7861` |
