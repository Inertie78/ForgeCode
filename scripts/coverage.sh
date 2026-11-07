#!/usr/bin/env bash
# scripts/coverage.sh

# Run pytest with coverage + term/HTML reports.
#
# Environment variables:
#   COVERAGE_THRESHOLD — minimum coverage % (0 = non-blocking, default)
#   PYTEST_EXTRA_ARGS  — extra pytest arguments (optional)
#
# Usage:
#   ./scripts/coverage.sh
#   COVERAGE_THRESHOLD=80 ./scripts/coverage.sh
#   ./scripts/coverage.sh tests/e2e/

set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
cd "$PROJECT_ROOT" || exit 1

COVERAGE_THRESHOLD="${COVERAGE_THRESHOLD:-0}"
PYTEST_EXTRA_ARGS="${PYTEST_EXTRA_ARGS:-}"

echo "📊 Running tests with coverage (threshold: ${COVERAGE_THRESHOLD}%)..."
echo ""

# shellcheck disable=SC2086
set +e
pytest \
    --cov=forgecode \
    --cov-report=term-missing \
    --cov-report=html:htmlcov \
    --cov-fail-under="${COVERAGE_THRESHOLD}" \
    ${PYTEST_EXTRA_ARGS} \
    "$@"
EXIT_CODE=$?
set -e

echo ""
if [ -d "htmlcov" ]; then
    echo "📊 HTML report: file://$(pwd)/htmlcov/index.html"
fi

exit "$EXIT_CODE"
