#!/usr/bin/env bash

set -u

echo "🚀 Starting ForgeCode Automated Tests"
echo "====================================="

# ------------------------------------------------------------
# Se placer dans le répertoire du projet
# ------------------------------------------------------------

cd "$(dirname "$0")" || exit 1

PROJECT_ROOT="$(pwd)"
PYTHON="${PYTHON:-python3}"

# ------------------------------------------------------------
# Nettoyage contrôlé
# ------------------------------------------------------------

cleanup() {
    local exit_code=$?

    echo ""
    echo "🧹 Cleaning test workspace..."

    "$PYTHON" -c '
from pathlib import Path
import shutil

workspace = Path("workspace")

for name in (
    "test.txt",
    "factorial.py",
    "test_factorial.py",
):
    path = workspace / name

    if path.is_file() or path.is_symlink():
        path.unlink()

src = workspace / "src"

if src.is_dir():
    shutil.rmtree(src)
elif src.exists() or src.is_symlink():
    src.unlink()
' 2>/dev/null || true

    exit "$exit_code"
}

trap cleanup EXIT
trap 'exit 130' INT TERM

# ------------------------------------------------------------
# Vérifications
# ------------------------------------------------------------

if [ ! -f "$PROJECT_ROOT/test_forgecode_automated.py" ]; then
    echo "❌ test_forgecode_automated.py not found."
    exit 1
fi

if [ ! -f "$PROJECT_ROOT/config/models.json" ]; then
    echo "❌ config/models.json not found."
    exit 1
fi

# ------------------------------------------------------------
# Vérification Python
# ------------------------------------------------------------

if ! "$PYTHON" -c "import sys; print(sys.version)" >/dev/null 2>&1; then
    echo "❌ Python is not available: $PYTHON"
    exit 1
fi

# ------------------------------------------------------------
# Tests
#
# IMPORTANT :
# On ne démarre PAS main.py ici.
#
# test_forgecode_automated.py construit directement :
#   CLIContext
#   ModelManager
#   CommandRouter
#
# Cela évite de lancer une boucle interactive qui attend
# sur stdin et provoque EOFError lorsqu'elle tourne en arrière-plan.
# ------------------------------------------------------------

echo ""
echo "🧪 Running ForgeCode automated test suite..."
echo ""

exec "$PYTHON" \
    "$PROJECT_ROOT/test_forgecode_automated.py" \
    "$@"
