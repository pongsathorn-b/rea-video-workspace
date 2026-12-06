"""Shared paths, JSON helpers, Gemini CLI wrapper, and Composio CLI wrapper for DJ Gor Gai automation."""
import datetime as dt
import json
import os
import re
import subprocess

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
GORGAI_DIR = os.path.join(ROOT, "gorgai")
CONFIG_PATH = os.path.join(GORGAI_DIR, "config.json")
CATALOGUE_PATH = os.path.join(GORGAI_DIR, "catalogue.json")
LEDGER_PATH = os.path.join(GORGAI_DIR, "episodes.json")
ENGINE_DIR = os.path.join(ROOT, "codefilm", "films", "gorgai-auto")
EPISODES_DIR = os.path.join(ENGINE_DIR, "episodes")
MEDIA_DIR = os.path.join(ROOT, "media")


def now_utc():
    return dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat()


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save_json(path, data):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
        f.write("\n")
    os.replace(tmp, path)


def config():
    return load_json(CONFIG_PATH)


def catalogue():
    return load_json(CATALOGUE_PATH)


def ledger():
    return load_json(LEDGER_PATH, {"episodes": []})


def find_cat(slug):
    for ep in catalogue()["episodes"]:
        if ep["slug"] == slug:
            return ep
    raise KeyError(f"Episode slug not found in gorgai/catalogue.json: {slug}")


def extract_json(text):
    """Extract the first JSON object from an LLM reply (handles fenced code blocks or log prefixes)."""
    m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
    if m:
        return json.loads(m.group(1))
    start = text.find("{")
    end = text.rfind("}")
    if start != -1 and end > start:
        return json.loads(text[start : end + 1])
    raise ValueError(f"No JSON object found in output:\n{text[:500]}")


def gemini_analyze(inputs, prompt, model=None, timeout=180, retries=3):
    """Run `gemini-api analyze` with retry + fallback model on transient 503/429 errors."""
    import time
    models = [model] if model else ["gemini-4-hydrogen", "gemini-4-hydrogen", "gemini-4-neon"]
    last_err = None
    for attempt in range(max(retries, len(models))):
        m = models[min(attempt, len(models) - 1)]
        cmd = ["gemini-api", "analyze"]
        if m:
            cmd += ["-m", m]
        for path in inputs:
            cmd += ["-i", path]
        cmd.append(prompt)
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if res.returncode == 0:
            return extract_json(res.stdout)
        err = res.stderr or res.stdout
        last_err = f"gemini-api analyze failed (model={m}, rc={res.returncode}): {err}"
        if any(code in err for code in ("503", "service_unavailable", "429", "high demand")) and attempt + 1 < len(models):
            time.sleep(5 * (attempt + 1))
            continue
        break
    raise RuntimeError(last_err)


def composio_exec(slug, data, account=None, timeout=120):
    """Execute a Composio tool via CLI and return parsed JSON."""
    cmd = ["composio", "execute", slug]
    if account:
        cmd += ["--account", account]
    cmd += ["-d", json.dumps(data, ensure_ascii=False)]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
    if res.returncode != 0:
        raise RuntimeError(f"composio execute {slug} failed: {res.stderr or res.stdout}")
    return extract_json(res.stdout)
