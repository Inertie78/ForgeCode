tree -l -L 5 -I "test|*.pyc|*.pyo|__pycache__|*.old|*.venv|*workspace"

source .venv/bin/activate

history | grep "mot-cle"

TODO Phase 2 :
- Investiguer pourquoi validate_plan() transforme run_tests
  en run_command avec placeholder.
- Vérifier la logique de fallback dans plan_validator.py.
