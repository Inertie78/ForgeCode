tree -l -L 5 -I "test|*.pyc|*.pyo|__pycache__|*.old|*.venv|*workspace"

source .venv/bin/activate

history | grep "mot-cle"

TODO Phase 2 :
- Investiguer pourquoi validate_plan() transforme run_tests
  en run_command avec placeholder.
- Vérifier la logique de fallback dans plan_validator.py.

-----

cd ~/Documents/programmation

tar --exclude='ForgeCode/.venv' \
    --exclude='ForgeCode/.git' \
    --exclude='ForgeCode/__pycache__' \
    --exclude='ForgeCode/**/__pycache__' \
    --exclude='ForgeCode/*.egg-info' \
    --exclude='ForgeCode/**/*.egg-info' \
    --exclude='ForgeCode/logs' \
    --exclude='ForgeCode/workspace' \
    --exclude='ForgeCode/.pytest_cache' \
    --exclude='ForgeCode/.ruff_cache' \
    --exclude='ForgeCode/.mypy_cache' \
    -czf forgecode-audit.tar.gz ForgeCode

------

cd ~/Documents/programmation/ForgeCode

{
  for f in $(find src/ tests/ -type f \( -name "*.py" -o -name "*.toml" -o -name "*.json" -o -name "*.md" \) | sort); do
    echo ""
    echo "=== $f ==="
    echo ""
    cat "$f"
    echo ""
  done
} > ~/forgecode-all.txt

ls -lh ~/forgecode-all.txt

-----

cd ~/Documents/programmation/ForgeCode

# Core uniquement
{
  for f in $(find src/forgecode/core/ -name "*.py" | sort); do
    echo "=== $f ==="
    cat "$f"
    echo ""
  done
} > ~/forgecode-core.txt

# Agents uniquement
{
  for f in $(find src/forgecode/agents/ -name "*.py" | sort); do
    echo "=== $f ==="
    cat "$f"
    echo ""
  done
} > ~/forgecode-agents.txt

# etc.
ls -lh ~/forgecode-*.txt


-----

cd ~/Documents/programmation/ForgeCode || exit 1

{
  for f in \
    docs/suivi/etape_6.md \
    docs/suivi/etape_7.md \
    docs/suivi/etape_8.md \
    docs/suivi/etape_9.md \
    docs/suivi/etape_10.md \
    docs/suivi/etape_11.md \
    docs/suivi/etape_12.md \
    docs/suivi/etape_13.md \
    docs/suivi/etape_14.md \
    docs/suivi/etape_15.md \
    docs/suivi/etape_16.md \
    docs/suivi/etape_17.md \
    docs/suivi/etape_18.md \
    docs/suivi/etape_19.md \
    docs/suivi/etape_20.md \
    docs/suivi/etape_21.md \
    docs/suivi/etape_22.md \
    docs/suivi/etape_23.md \
    docs/suivi/etape_24.md \
    docs/suivi/etape_25.md \
    docs/suivi/etape_26.md \
    docs/suivi/etape_27.md \
    docs/suivi/etape_28.md \
    docs/suivi/etape_29.md \
    docs/suivi/etape_30.md
  do
    echo ""
    echo "=== $f ==="
    echo ""
    cat "$f" 2>/dev/null || echo "(absent ou vide)"
  done
} > ~/forgecode-faire.txt

wc -l ~/forgecode-faire.txt
