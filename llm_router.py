"""
llm_router.py — Unified LLM router

Supports two FREE providers:
  1. Groq           — ultra-fast, rate-limited (~14,400 req/day free tier)
                      Models: llama-3.3-70b-versatile, llama-3.1-8b-instant,
                              mixtral-8x7b-32768, gemma2-9b-it
  2. HuggingFace    — no hard daily limit, uses router.huggingface.co (new URL)
     Inference API    Models: meta-llama/Llama-3.3-70B-Instruct,
                              meta-llama/Meta-Llama-3-8B-Instruct,
                              mistralai/Mistral-7B-Instruct-v0.3,
                              HuggingFaceH4/zephyr-7b-beta,
                              meta-llama/Llama-3.2-3B-Instruct

Auto-fallback: if Groq returns 429 rate-limit → retries on HF Llama-3.3-70B.

NOTE: HuggingFace moved from
        https://api-inference.huggingface.co   (deprecated, returns 410)
      to
        https://router.huggingface.co          (current, as of 2025)
"""

import os
import time
import requests
from dotenv import load_dotenv

load_dotenv()

# ── Model catalogues ──────────────────────────────────────────────

GROQ_MODELS = {
    "llama-3.3-70b (Groq)":      "llama-3.3-70b-versatile",
    "llama-3.1-8b fast (Groq)":  "llama-3.1-8b-instant",
    "mixtral-8x7b (Groq)":       "mixtral-8x7b-32768",
    "gemma2-9b (Groq)":          "gemma2-9b-it",
}

HF_MODELS = {
    "Llama-3.3-70B (HuggingFace)":  "meta-llama/Llama-3.3-70B-Instruct",
    "Llama-3-8B (HuggingFace)":     "meta-llama/Meta-Llama-3-8B-Instruct",
    "Mistral-7B (HuggingFace)":     "mistralai/Mistral-7B-Instruct-v0.3",
    "Zephyr-7B (HuggingFace)":      "HuggingFaceH4/zephyr-7b-beta",
    "Llama-3.2-3B (HuggingFace)":   "meta-llama/Llama-3.2-3B-Instruct",
}

ALL_MODELS = {**GROQ_MODELS, **HF_MODELS}

DEFAULT_MODEL_LABEL = "llama-3.3-70b (Groq)"

# New HF router base URL (the old api-inference.huggingface.co is deprecated/410)
HF_ROUTER_BASE = "https://router.huggingface.co"


# ── Provider detection ────────────────────────────────────────────

def _detect_provider(model_label: str) -> str:
    if "(HuggingFace)" in model_label:
        return "hf"
    if "(Groq)" in model_label:
        return "groq"
    provider = os.getenv("LLM_PROVIDER", "").lower()
    if provider == "groq":
        return "groq"
    if provider in ("hf", "huggingface"):
        return "hf"
    return "groq" if os.getenv("GROQ_API_KEY") else "hf"


# ── Groq call ─────────────────────────────────────────────────────

def _call_groq(system: str, user: str, model_id: str) -> str:
    try:
        import groq as _groq
    except ImportError:
        raise RuntimeError("groq package not installed. Run: pip install groq")

    api_key = os.getenv("GROQ_API_KEY", "")
    if not api_key:
        raise RuntimeError(
            "GROQ_API_KEY not set in .env — "
            "get a free key at https://console.groq.com "
            "or switch to a HuggingFace model in the dropdown."
        )

    client = _groq.Groq(api_key=api_key)
    r = client.chat.completions.create(
        model=model_id,
        messages=[
            {"role": "system", "content": system},
            {"role": "user",   "content": user},
        ],
        max_tokens=4096,
        temperature=0.3,
    )
    return r.choices[0].message.content


# ── HuggingFace call (router.huggingface.co) ──────────────────────

def _call_hf(system: str, user: str, model_id: str) -> str:
    """
    Calls the HuggingFace Inference Router (free tier).
    Endpoint: https://router.huggingface.co/<provider>/v1/chat/completions

    The router automatically selects the best backend provider
    (Nebius, Novita, Cerebras, etc.) for the given model.
    Requires HF_TOKEN with at least 'read' scope.
    """
    hf_token = os.getenv("HF_TOKEN", "")
    if not hf_token:
        raise RuntimeError(
            "HF_TOKEN not set — needed for HuggingFace models. "
            "Get a free token at https://huggingface.co/settings/tokens"
        )

    # router.huggingface.co uses provider-based routing.
    # "auto" lets HF pick the fastest available provider automatically.
    url = f"{HF_ROUTER_BASE}/v1/chat/completions"

    headers = {
        "Authorization": f"Bearer {hf_token}",
        "Content-Type":  "application/json",
    }

    payload = {
        "model":       model_id,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user",   "content": user},
        ],
        "max_tokens":  4096,
        "temperature": 0.3,
        "stream":      False,
    }

    for attempt in range(1, 4):
        try:
            resp = requests.post(url, headers=headers, json=payload, timeout=180)
        except requests.exceptions.Timeout:
            if attempt < 3:
                print(f"[HF Router] Timeout on attempt {attempt}, retrying …")
                time.sleep(5)
                continue
            raise RuntimeError("HuggingFace Router: request timed out after 3 attempts")

        if resp.status_code == 200:
            data = resp.json()
            # Standard OpenAI-compatible response
            if "choices" in data and data["choices"]:
                return data["choices"][0]["message"]["content"]
            # Fallback shapes
            if "generated_text" in data:
                return data["generated_text"]
            if isinstance(data, list) and data:
                return data[0].get("generated_text", str(data[0]))
            raise RuntimeError(f"HF Router: unexpected response shape: {str(data)[:200]}")

        if resp.status_code == 401:
            raise RuntimeError(
                "HuggingFace 401 Unauthorized — "
                "check HF_TOKEN in .env (needs at least 'read' scope). "
                "Get one at https://huggingface.co/settings/tokens"
            )

        if resp.status_code == 404:
            raise RuntimeError(
                f"HuggingFace 404 — model '{model_id}' not found on router. "
                "Try a different model from the dropdown."
            )

        if resp.status_code == 422:
            raise RuntimeError(
                f"HuggingFace 422 — model '{model_id}' may require accepting terms. "
                f"Visit https://huggingface.co/{model_id} and accept the license, "
                "then retry."
            )

        if resp.status_code == 429:
            wait = 30
            print(f"[HF Router] Rate limited (attempt {attempt}/3) — waiting {wait}s …")
            time.sleep(wait)
            continue

        if resp.status_code == 503:
            wait_hint = 20
            try:
                wait_hint = min(int(resp.json().get("estimated_time", 20)), 60)
            except Exception:
                pass
            print(f"[HF Router] Service unavailable (attempt {attempt}/3) "
                  f"— waiting {wait_hint}s …")
            time.sleep(wait_hint)
            continue

        # Any other error — raise immediately with helpful text
        raise RuntimeError(
            f"HuggingFace Router error {resp.status_code}: {resp.text[:400]}"
        )

    raise RuntimeError("HuggingFace Router: max retries exceeded")


# ── Public API ────────────────────────────────────────────────────

def call_llm(
    system: str,
    user: str,
    model_label: str = DEFAULT_MODEL_LABEL,
    auto_fallback: bool = True,
) -> str:
    """
    Call the selected LLM. If Groq returns a rate-limit error and
    auto_fallback=True, automatically retries on HuggingFace Llama-3.3-70B.
    """
    model_id = ALL_MODELS.get(model_label, ALL_MODELS[DEFAULT_MODEL_LABEL])
    provider = _detect_provider(model_label)

    try:
        return _call_groq(system, user, model_id) if provider == "groq" \
               else _call_hf(system, user, model_id)

    except Exception as e:
        err_str = str(e).lower()
        # Auto-fallback: Groq rate-limit → HuggingFace
        if auto_fallback and provider == "groq" and \
                any(kw in err_str for kw in ("429", "rate", "limit", "quota")):
            print("[LLM Router] Groq rate-limited — falling back to HF Llama-3.3-70B …")
            return _call_hf(system, user, HF_MODELS["Llama-3.3-70B (HuggingFace)"])
        raise


def get_model_choices() -> list:
    """Grouped model list for the Gradio dropdown."""
    return (list(GROQ_MODELS.keys())
            + ["── HuggingFace Models ──"]
            + list(HF_MODELS.keys()))


def get_provider_label(model_label: str) -> str:
    if "(HuggingFace)" in model_label:
        return "🤗 HuggingFace Inference Router (router.huggingface.co)"
    if "(Groq)" in model_label:
        return "⚡ Groq (ultra-fast)"
    return "unknown"
