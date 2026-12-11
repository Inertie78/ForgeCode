
#!/usr/bin/env python3
import json
import os
import urllib.request
from pathlib import Path

ROOT = Path.cwd()
MODEL = "qwen3-coder:30b"
NUM_CTX = int(os.getenv("NUM_CTX", "16384"))
NUM_PREDICT = 512
MAX_CHARS = 45000

extensions = {".py", ".md", ".toml", ".yaml", ".yml"}
excluded = {
    ".venv", "venv", "__pycache__", ".git",
    "node_modules", "dist", "build", ".pytest_cache", ".old"
}

files = []
total_chars = 0

for path in sorted(ROOT.rglob("*")):
    if not path.is_file() or path.suffix.lower() not in extensions:
        continue
    if any(part in excluded for part in path.parts):
        continue

    try:
        content = path.read_text(errors="replace")
    except OSError:
        continue

    remaining = MAX_CHARS - total_chars
    if remaining <= 0:
        break

    content = content[:remaining]
    files.append(f"\n\n### FILE: {path.relative_to(ROOT)}\n{content}")
    total_chars += len(content)

prompt = (
    "Analyse cette base de code ForgeCode. "
    "Identifie son architecture, les responsabilités des modules, "
    "les dépendances, les problèmes potentiels et propose "
    "cinq améliorations prioritaires. Justifie tes conclusions "
    "en te basant sur les fichiers fournis.\n"
    + "".join(files)
)

payload = {
    "model": MODEL,
    "prompt": prompt,
    "stream": False,
    "options": {
        "num_ctx": NUM_CTX,
        "num_predict": NUM_PREDICT,
        "temperature": 0
    }
}

request = urllib.request.Request(
    "http://localhost:11434/api/generate",
    data=json.dumps(payload).encode(),
    headers={"Content-Type": "application/json"}
)

print(f"Fichiers : {len(files)}")
print(f"Caractères : {total_chars}")
print(f"Contexte demandé : {NUM_CTX}")

with urllib.request.urlopen(request, timeout=900) as response:
    data = json.loads(response.read())

for key in [
    "prompt_eval_count",
    "eval_count",
    "total_duration",
    "load_duration"
]:
    print(f"{key}: {data.get(key)}")

for label, count, duration in [
    ("prompt_eval_rate",
     data.get("prompt_eval_count"),
     data.get("prompt_eval_duration")),
    ("eval_rate",
     data.get("eval_count"),
     data.get("eval_duration"))
]:
    if count is not None and duration:
        print(f"{label}: {count / (duration / 1e9):.2f} tokens/s")

print("\n--- Réponse du modèle ---")
print(data.get("response", "")[:1500])
