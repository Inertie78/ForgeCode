# ============================================
# CLEAN
# ============================================

.PHONY: clean clean-docker clean-workspace reset

clean:
	@echo "🧹 Nettoyage complet des fichiers temporaires et caches..."
	@echo "🗑️ Suppression des fichiers .pyc..."
	find . -name "*.pyc" -delete || true
	@echo "🗑️ Suppression des répertoires __pycache__..."
	find . -type d -name "__pycache__" -prune -exec rm -rf {} + || true
	@echo "🗑️ Suppression du cache pytest..."
	rm -rf .pytest_cache/
	@echo "🗑️ Suppression du cache coverage..."
	rm -rf .coverage coverage.xml htmlcov/
	@echo "🗑️ Suppression du cache mypy..."
	rm -rf .mypy_cache/
	@echo "🗑️ Suppression des logs..."
	rm -f logs/*.log 2>/dev/null || true
	@echo "🗑️ Suppression des rapports de test..."
	rm -f test_report.json 2>/dev/null || true
	rm -f .forgecode_patch.json 2>/dev/null || true
	@echo "✅ Nettoyage terminé."
	@echo "ℹ️ Le workspace/ n'a pas été modifié."

clean-docker:
	@echo "🧹 Nettoyage Docker..."
	docker system prune -af --volumes

clean-workspace:
	@echo "🧹 Cleaning controlled test workspace..."
	$(PYTHON) -c "from pathlib import Path; import shutil; w=Path('workspace'); [p.unlink() for p in [w/'test.txt', w/'factorial.py', w/'test_factorial.py'] if p.exists() and p.is_file()]; shutil.rmtree(w/'src', ignore_errors=True)"
	@echo "✅ Test workspace cleaned."

reset: down clean clean-docker
	@echo "♻️ Reset complet terminé."
