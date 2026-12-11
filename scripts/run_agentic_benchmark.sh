## 5️⃣ `scripts/run_agentic_benchmark.sh` — script shell

#!/usr/bin/env bash
#
# run_agentic_benchmark.sh
#
# Enchaîne :
#   1. Vérification de l'environnement (Ollama, CUDA, tests)
#   2. Run minimal de validation (1 spec × 1 tâche)
#   3. Run complet (toutes les specs × toutes les tâches)
#   4. Classement pondéré
#
# Usage :
#   ./scripts/run_agentic_benchmark.sh
#   ./scripts/run_agentic_benchmark.sh --quick
#   ./scripts/run_agentic_benchmark.sh --skip-tests

set -euo pipefail

# ---------------------------------------------------------------------------
# CONFIG
# ---------------------------------------------------------------------------

REPO_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$REPO_ROOT"

VENV_ACTIVATE="$REPO_ROOT/.venv/bin/activate"
QUICK_MODE=0
SKIP_TESTS=0

for arg in "$@"; do
    case "$arg" in
        --quick)       QUICK_MODE=1 ;;
        --skip-tests)  SKIP_TESTS=1 ;;
        --help|-h)
            grep '^#' "$0" | sed 's/^# \{0,1\}//'
            exit 0
            ;;
    esac
done

# ---------------------------------------------------------------------------
# HELPERS
# ---------------------------------------------------------------------------

log_section() {
    echo ""
    echo "================================================================"
    echo "  $1"
    echo "================================================================"
    echo ""
}

log_ok()   { echo "✅ $1"; }
log_warn() { echo "⚠️  $1"; }
log_err()  { echo "❌ $1" >&2; }
log_info() { echo "ℹ️  $1"; }

# ---------------------------------------------------------------------------
# ÉTAPE 0 — VENV
# ---------------------------------------------------------------------------

log_section "ÉTAPE 0 — Environnement Python"

if [[ ! -f "$VENV_ACTIVATE" ]]; then
    log_err "Venv introuvable : $VENV_ACTIVATE"
    exit 1
fi

# shellcheck disable=SC1090
source "$VENV_ACTIVATE"
log_ok "Venv activé"

if [[ -n "${VIRTUAL_ENV:-}" ]]; then
    log_info "VIRTUAL_ENV=$VIRTUAL_ENV"
fi

# ---------------------------------------------------------------------------
# ÉTAPE 1 — VÉRIFICATIONS
# ---------------------------------------------------------------------------

log_section "ÉTAPE 1 — Vérifications préalables"

# Ollama
if curl -sf http://localhost:11434/api/tags > /dev/null; then
    N_MODELS=$(curl -s http://localhost:11434/api/tags \
        | python -c "import sys, json; print(len(json.load(sys.stdin)['models']))")
    log_ok "Ollama actif ($N_MODELS modèles)"
else
    log_warn "Ollama inaccessible sur http://localhost:11434"
    log_info "Démarre-le : ollama serve &"
    if [[ $QUICK_MODE -eq 0 ]]; then
        log_err "Impossible de continuer sans Ollama."
        exit 1
    fi
fi

# CUDA (optionnel)
if python -c "from llama_cpp import llama_cpp; \
    exit(0 if llama_cpp.llama_supports_gpu_offload() else 1)" 2>/dev/null; then
    log_ok "CUDA disponible pour llama.cpp"
else
    log_warn "CUDA indisponible ou llama_cpp non installé"
    log_info "Les specs llama_cpp-GPU échoueront peut-être"
fi

# Modèles Ollama requis
REQUIRED_OLLAMA_MODEL="llama3.1:8b"
if curl -s http://localhost:11434/api/tags \
    | python -c "import sys, json; \
        models=[m['name'] for m in json.load(sys.stdin)['models']]; \
        exit(0 if '$REQUIRED_OLLAMA_MODEL' in models else 1)"; then
    log_ok "Modèle Ollama présent : $REQUIRED_OLLAMA_MODEL"
else
    log_warn "Modèle Ollama manquant : $REQUIRED_OLLAMA_MODEL"
    log_info "Commande : ollama pull $REQUIRED_OLLAMA_MODEL"
    if [[ $QUICK_MODE -eq 0 ]]; then
        log_err "Impossible de continuer sans le modèle."
        exit 1
    fi
fi

# GGUF llama.cpp
GGUF="/media/inertie/weights/models/gguf/Llama-3.1-8B-Instruct-Q4_K_M.gguf"
if [[ -f "$GGUF" ]]; then
    log_ok "GGUF présent : $GGUF"
else
    log_warn "GGUF manquant : $GGUF"
fi

# Tests (sauf si --skip-tests)
if [[ $SKIP_TESTS -eq 0 ]]; then
    log_info "Vérification de la suite de tests…"
    if pytest -q 2>&1 | tail -1 | grep -q "passed"; then
        log_ok "Tests verts"
    else
        log_warn "Tests non verts — le benchmark peut continuer"
    fi
fi

# ---------------------------------------------------------------------------
# ÉTAPE 2 — LISTER
# ---------------------------------------------------------------------------

log_section "ÉTAPE 2 — Specs et tâches disponibles"

forge benchmark --list-specs
forge benchmark --list-tasks

# ---------------------------------------------------------------------------
# ÉTAPE 3 — RUN MINIMAL
# ---------------------------------------------------------------------------

log_section "ÉTAPE 3 — Run minimal de validation"
log_info "1 spec × 1 tâche × 1 run (fibonacci)"

forge benchmark \
    --spec llama3.1-8b-q4km-ollama \
    --task fibonacci \
    --runs 1 \
    --warmup 0

log_ok "Run minimal terminé"
log_info "Rapport : src/forgecode/benchmarks/agentic/report.md"

if [[ ! -f "src/forgecode/benchmarks/agentic/report.md" ]]; then
    log_err "Rapport introuvable — run minimal échoué."
    exit 1
fi

# ---------------------------------------------------------------------------
# ÉTAPE 4 — RUN COMPLET (sauf en mode quick)
# ---------------------------------------------------------------------------

if [[ $QUICK_MODE -eq 0 ]]; then
    log_section "ÉTAPE 4 — Run complet"
    log_info "Toutes les specs × toutes les tâches × 1 run"

    forge benchmark --runs 1

    log_ok "Run complet terminé"
else
    log_info "Mode --quick : run complet sauté"
fi

# ---------------------------------------------------------------------------
# ÉTAPE 5 — CLASSEMENT
# ---------------------------------------------------------------------------

log_section "ÉTAPE 5 — Classement pondéré"

forge rank

log_ok "Classement terminé"
log_info "Rapport : src/forgecode/benchmarks/ranking/report.md"

# ---------------------------------------------------------------------------
# FIN
# ---------------------------------------------------------------------------

log_section "🎉 Benchmark terminé"

echo "Rapports générés :"
echo "  • src/forgecode/benchmarks/agentic/report.md"
echo "  • src/forgecode/benchmarks/ranking/report.md"
echo ""
echo "Archives JSON :"
echo "  • src/forgecode/benchmarks/agentic/runs/current.json"
echo "  • src/forgecode/benchmarks/ranking/runs/current.json"
echo ""
echo "Prochaine étape : analyser les rapports."
