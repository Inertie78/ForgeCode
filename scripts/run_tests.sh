#!/usr/bin/env bash

set -u

echo "🚀 Starting ForgeCode Automated Tests"
echo "====================================="

# Déterminer les chemins absolus
SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Travailler depuis la racine du projet
cd "$PROJECT_ROOT" || exit 1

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

# Vérifier le fichier de tests
if [ ! -f "$SCRIPT_DIR/test_forgecode_automated.py" ]; then
    echo "❌ Test file not found: $SCRIPT_DIR/test_forgecode_automated.py"
    exit 1
fi

# Vérifier la configuration
if [ ! -f "$PROJECT_ROOT/config/models.json" ]; then
    echo "❌ Configuration not found: $PROJECT_ROOT/config/models.json"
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
    "$SCRIPT_DIR/test_forgecode_automated.py" \
    "$@"
