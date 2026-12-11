
#!/usr/bin/env python3
"""Benchmark architectural de ForgeCode avec Qwen3-Coder 30B."""

import argparse
import json
import time
import urllib.request
import urllib.error
from datetime import datetime
from pathlib import Path

MODEL = "qwen3-coder:30b"
API = "http://localhost:11434/api/generate"

DEFAULT_NUM_CTX = 32768
DEFAULT_NUM_PREDICT = 4096
DEFAULT_TARGET_CHARS = 90000

EXCLUDED = {
    ".git", ".venv", "venv", "__pycache__",
    "node_modules", ".pytest_cache", ".mypy_cache",
    "dist", "build", ".idea", ".tox",
    "htmlcov", ".ruff_cache", ".old"
}

EXTENSIONS = {
    ".py", ".md", ".toml", ".yaml", ".yml",
    ".json", ".ini", ".cfg", ".sql"
}


def find_project_root():
    """Retrouve ForgeCode depuis scripts/ ou un autre sous-dossier."""
    current = Path(__file__).resolve().parent

    for candidate in (current, *current.parents):
        if (
            (candidate / "pyproject.toml").exists()
            or (candidate / "src" / "forgecode").is_dir()
        ):
            return candidate

    raise RuntimeError(
        "Racine ForgeCode introuvable. "
        "Vérifie la présence de pyproject.toml ou src/forgecode."
    )


def collect_project_context(root, target_chars):
    files = []

    for path in root.rglob("*"):
        if not path.is_file():
            continue

        relative = path.relative_to(root)

        if any(part in EXCLUDED for part in relative.parts):
            continue

        if path.suffix.lower() not in EXTENSIONS:
            continue

        try:
            content = path.read_text(
                encoding="utf-8",
                errors="strict"
            )
        except (UnicodeDecodeError, OSError):
            continue

        if content.strip():
            files.append((path, content))

    # Priorité au code Python, puis à la documentation.
    files.sort(
        key=lambda item: (
            item[0].suffix.lower() == ".py",
            len(item[1])
        ),
        reverse=True
    )

    sections = []
    total_chars = 0
    included_files = 0

    for path, content in files:
        if total_chars >= target_chars:
            break

        remaining = target_chars - total_chars
        content = content[:remaining]

        sections.append(
            f"\n\n### FILE: {path.relative_to(root)}\n"
            f"```text\n{content}\n```\n"
        )

        total_chars += len(content)
        included_files += 1

    print(f"Racine du projet : {root}")
    print(f"Fichiers trouvés : {len(files)}")
    print(f"Fichiers inclus : {included_files}")
    print(f"Caractères chargés : {total_chars:,}")

    return "\n".join(sections)


def build_prompt(context):
    return f"""
Tu es un architecte logiciel senior spécialisé en Python,
systèmes multi-agents et ingénierie logicielle.

Tu dois réaliser un audit technique approfondi du projet ForgeCode.

Analyse exclusivement les fichiers fournis.
Ne fabrique aucune fonctionnalité, aucun fichier et aucune dépendance.

MISSION :

1. Architecture globale
   - Organisation des modules
   - Responsabilités
   - Flux d'exécution

2. Dépendances
   - Dépendances entre packages
   - Couplage
   - Dépendances circulaires potentielles

3. Système multi-agents
   - Orchestrateur
   - Planner
   - Coding
   - Debugger
   - Reviewer
   - Architect
   - Analysis
   - Fallback

4. Gestion des modèles
   - Model manager
   - Routing
   - Scoring
   - Fallback
   - Gestion du contexte

5. Qualité logicielle
   - Tests
   - Pylint
   - Xenon
   - Complexité
   - Maintenabilité

6. Performance
   - Appels LLM
   - Gestion mémoire
   - Concurrence
   - Temps d'exécution

7. Risques
   - Identifier les problèmes réels
   - Distinguer les risques des problèmes confirmés
   - Justifier chaque constat par les fichiers concernés

8. Améliorations
   - Priorité critique
   - Priorité haute
   - Priorité moyenne
   - Propositions concrètes

9. Synthèse
   - État architectural
   - Points forts
   - Faiblesses
   - Plan d'amélioration progressif

IMPORTANT :
Ne te contente pas de décrire les noms des modules.
Analyse réellement leur contenu et leurs interactions.
Si une information manque, indique-le explicitement.

CONTEXTE DU PROJET :

{context}

FIN DU CONTEXTE.

Produis un rapport technique détaillé et structuré.
"""


def save_results(result, prompt, config, elapsed, root):
    output_dir = root / "benchmarks" / "results"
    output_dir.mkdir(parents=True, exist_ok=True)

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    report_path = output_dir / f"benchmark_32k_{timestamp}.md"
    json_path = output_dir / f"benchmark_32k_{timestamp}.json"

    response = result.get("response", "")

    report = f"""# Benchmark ForgeCode — Qwen3-Coder 30B

Date : {timestamp}

## Configuration

- Modèle : {MODEL}
- Contexte demandé : {config["num_ctx"]}
- Génération maximale : {config["num_predict"]}
- Prompt : {len(prompt):,} caractères

## Résultats

- Prompt tokens : {result.get("prompt_eval_count", 0)}
- Réponse tokens : {result.get("eval_count", 0)}
- Prompt eval : {result.get("prompt_eval_duration", 0)}
- Eval duration : {result.get("eval_duration", 0)}
- Temps total : {result.get("total_duration", 0)}
- Wall clock : {elapsed:.2f} secondes

## Réponse complète

{response}
"""

    report_path.write_text(report, encoding="utf-8")

    json_data = {
        "timestamp": timestamp,
        "model": MODEL,
        "configuration": config,
        "elapsed_seconds": elapsed,
        "prompt_characters": len(prompt),
        "response": response,
        "metrics": {
            key: result.get(key)
            for key in (
                "prompt_eval_count",
                "prompt_eval_duration",
                "eval_count",
                "eval_duration",
                "total_duration",
                "load_duration"
            )
        }
    }

    json_path.write_text(
        json.dumps(json_data, indent=2, ensure_ascii=False),
        encoding="utf-8"
    )

    print(f"\nRapport Markdown : {report_path}")
    print(f"Résultats JSON : {json_path}")


def main():
    parser = argparse.ArgumentParser(
        description="Benchmark architectural ForgeCode / Ollama"
    )

    parser.add_argument("--ctx", type=int, default=DEFAULT_NUM_CTX)
    parser.add_argument("--predict", type=int, default=DEFAULT_NUM_PREDICT)
    parser.add_argument("--chars", type=int, default=DEFAULT_TARGET_CHARS)
    parser.add_argument("--model", default=MODEL)
    parser.add_argument("--timeout", type=int, default=900)

    args = parser.parse_args()

    if args.ctx <= 0 or args.predict <= 0 or args.chars <= 0:
        parser.error("ctx, predict et chars doivent être positifs.")

    root = find_project_root()

    config = {
        "num_ctx": args.ctx,
        "num_predict": args.predict,
        "target_chars": args.chars
    }

    print("=" * 65)
    print(f"BENCHMARK FORGECODE — {args.model}")
    print("=" * 65)

    context = collect_project_context(root, args.chars)
    prompt = build_prompt(context)

    print(f"\nContexte demandé : {args.ctx}")
    print(f"Génération maximale : {args.predict}")
    print(f"Prompt : {len(prompt):,} caractères")

    print("\nLancement du benchmark...\n")

    payload = {
        "model": args.model,
        "prompt": prompt,
        "stream": False,
        "keep_alive": "5m",
        "options": {
            "num_ctx": args.ctx,
            "num_predict": args.predict,
            "temperature": 0.0
        }
    }

    request = urllib.request.Request(
        API,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"}
    )

    start = time.time()

    try:
        with urllib.request.urlopen(
            request,
            timeout=args.timeout
        ) as response:
            result = json.loads(
                response.read().decode("utf-8")
            )

    except urllib.error.HTTPError as exc:
        print(f"Erreur HTTP Ollama : {exc.code}")
        print(exc.read().decode("utf-8", errors="replace"))
        return 1

    except (urllib.error.URLError, TimeoutError) as exc:
        print(f"Erreur de connexion Ollama : {exc}")
        return 1

    elapsed = time.time() - start

    print("\n" + "=" * 65)
    print("RÉSULTATS")
    print("=" * 65)

    for key in (
        "prompt_eval_count",
        "prompt_eval_duration",
        "eval_count",
        "eval_duration",
        "total_duration",
        "load_duration"
    ):
        print(f"{key}: {result.get(key)}")

    for label, count_key, duration_key in (
        ("prompt_eval_rate", "prompt_eval_count", "prompt_eval_duration"),
        ("eval_rate", "eval_count", "eval_duration")
    ):
        count = result.get(count_key, 0)
        duration = result.get(duration_key, 0)

        if count and duration:
            print(f"{label}: {count / (duration / 1e9):.2f} tokens/s")

    print(f"wall_clock: {elapsed:.2f} secondes")

    prompt_tokens = result.get("prompt_eval_count", 0)
    eval_tokens = result.get("eval_count", 0)
    response_text = result.get("response", "")

    print("\n" + "=" * 65)
    print("VALIDATION")
    print("=" * 65)

    print(f"Prompt réellement traité : {prompt_tokens}")
    print(f"Tokens générés : {eval_tokens}")
    print(f"Contexte : {args.ctx}")

    if prompt_tokens + args.predict > args.ctx:
        print("ATTENTION : marge théorique insuffisante.")
    else:
        print("OK : marge théorique disponible.")

    if eval_tokens >= args.predict:
        print("ATTENTION : génération probablement tronquée par num_predict.")
    else:
        print("OK : génération terminée avant la limite num_predict.")

    if result.get("done") is False:
        print("ATTENTION : Ollama indique une génération inachevée.")

    if prompt_tokens >= 20000:
        print("OK : test de gros contexte effectué.")
    else:
        print("ATTENTION : prompt inférieur à 20K tokens.")

    print("\n--- EXTRAIT DE LA RÉPONSE ---\n")
    print(response_text[:4000])

    save_results(result, prompt, config, elapsed, root)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
