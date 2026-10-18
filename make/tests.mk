# ============================================
# TESTS (pytest + automated)
# ============================================

.PHONY: \
	test test-automated test-automated-verbose test-report \
	test-filesystem test-ast test-patch test-project test-shell \
	test-web test-git test-autonomous test-system test-slash \
	test-full compile

# --- Pytest unit tests ---

test:
	@echo ""
	@echo "========================================"
	@echo " PYTEST (ENVIRONMENT=test)"
	@echo "========================================"
	@echo "🧹 Nettoyage du cache pytest..."
	rm -rf .pytest_cache
	@echo "🧹 Nettoyage des __pycache__..."
	find . -type d -name "__pycache__" -prune -exec rm -rf {} + || true
	$(TEST_ENV) $(PYTEST) -vv -s

# --- ForgeCode automated tests ---

test-automated:
	@echo "🧪 Running ForgeCode automated tests..."
	@echo "   ENVIRONMENT=$(or $(ENVIRONMENT),test) | OLLAMA_MAX_LOADED_MODELS=1 | TIMEOUT=$(AUTOMATED_TIMEOUT)s"
	$(TEST_ENV) $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER)

test-automated-verbose:
	@echo "🧪 Running ForgeCode automated tests (verbose)..."
	@echo "   ENVIRONMENT=debug | OLLAMA_MAX_LOADED_MODELS=1 | TIMEOUT=$(AUTOMATED_TIMEOUT)s"
	ENVIRONMENT=debug $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --verbose

test-report:
	@echo "📄 Showing ForgeCode test report..."
	@if [ -f test_report.json ]; then \
		$(PYTHON) -m json.tool test_report.json; \
	else \
		echo "❌ test_report.json not found."; \
		exit 1; \
	fi

# --- Test categories ---

test-filesystem:
	$(TEST_ENV) $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --test filesystem

test-ast:
	$(TEST_ENV) $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --test ast

test-patch:
	$(TEST_ENV) $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --test patch

test-project:
	$(TEST_ENV) $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --test project

test-shell:
	$(TEST_ENV) $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --test shell

test-web:
	$(TEST_ENV) $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --test web

test-git:
	$(TEST_ENV) $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --test git

test-autonomous:
	$(TEST_ENV) $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --test autonomous

test-system:
	$(TEST_ENV) $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --test system

test-slash:
	$(TEST_ENV) $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --test slash

# --- Full automated suite ---

test-full:
	@echo "🧪 Running full clean ForgeCode test suite (verbose)..."
	ENVIRONMENT=debug $(OLLAMA_ENV) timeout $(AUTOMATED_TIMEOUT) $(TEST_RUNNER) --test all --verbose

# --- Compilation check ---

compile:
	@echo "🐍 Vérification syntaxique Python..."
	$(PYTHON) -m py_compile \
		$(AUTOMATED_TEST) \
		tools/system/run_tests.py \
		tools/system/run_command.py
