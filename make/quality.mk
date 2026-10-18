# ============================================
# QUALITY (lint, complexity, maintainability, size)
# ============================================

.PHONY: quality complexity maintainability size lint

quality: complexity maintainability size lint test
	@echo ""
	@echo "========================================"
	@echo " QUALITY CHECK PASSED"
	@echo "========================================"

complexity:
	@echo ""
	@echo "========================================"
	@echo " XENON - GLOBAL COMPLEXITY"
	@echo "========================================"
	$(XENON) \
		--max-absolute B \
		--max-modules B \
		--max-average A \
		--ignore "$(EXCLUDES)" \
		$(SRC)

	@echo ""
	@echo "========================================"
	@echo " RADON - COMPLEX BLOCKS"
	@echo "========================================"
	$(RADON) cc $(SRC) -s --min C

maintainability:
	@echo ""
	@echo "========================================"
	@echo " RADON - MAINTAINABILITY"
	@echo "========================================"
	$(RADON) mi $(SRC) -s

size:
	@echo ""
	@echo "========================================"
	@echo " RADON - RAW METRICS"
	@echo "========================================"
	$(RADON) raw $(SRC) -s

lint:
	@echo ""
	@echo "========================================"
	@echo " PYLINT"
	@echo "========================================"
	$(PYLINT) $(SRC)
