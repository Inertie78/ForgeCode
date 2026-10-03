#!/usr/bin/env python3
"""
Audit ForgeCode — Compare la doc des 30 blocs avec l'arborescence réelle.

Usage:
    python audit_project.py

Sortie:
    audit_report.md
"""

from __future__ import annotations

import re
from pathlib import Path
from dataclasses import dataclass, field

ROOT = Path(__file__).parent


# ============================================================================
# SPÉCIFICATION DES BLOCS (d'après la doc etape_X.md)
# ============================================================================

@dataclass
class BlocSpec:
    """Spécification d'un bloc : fichiers/dossiers attendus."""
    number: int
    name: str
    priority: int  # 1 = critique, 5 = bonus
    expected: list[str] = field(default_factory=list)
    bonus: list[str] = field(default_factory=list)


BLOCS = [
    BlocSpec(
        number=1,
        name="Core Foundation",
        priority=1,
        expected=[
            "core/config.py",
            "core/constants.py",
            "core/logger.py",
            "core/exceptions.py",
            "core/registry.py",
            "core/events.py",
        ],
    ),
    BlocSpec(
        number=2,
        name="CLI Terminal",
        priority=1,
        expected=[
            "cli/",
            "cli/commands/",
            "cli/core/",
            "cli/ui/",
            "main.py",
        ],
    ),
    BlocSpec(
        number=3,
        name="LLM Layer",
        priority=1,
        expected=[
            "models/core/base.py",
            "models/backends/ollama/",
            "models/backends/llama_cpp/",
            "models/core/model_manager.py",
        ],
    ),
    BlocSpec(
        number=4,
        name="Agent Engine",
        priority=1,
        expected=[
            "agents/core/base_agent.py",
            "agents/specialized/",
            "agents/orchestrator/",
            "agents/react/",
        ],
    ),
    BlocSpec(
        number=5,
        name="Tool System",
        priority=1,
        expected=[
            "tools/base_tool.py",
            "tools/system/",
            "tools/git/",
            "tools/ast/",
            "tools/project/",
            "tools/shell/",
            "tools/web/",
        ],
    ),
    BlocSpec(
        number=6,
        name="Context Engine",
        priority=2,
        expected=[
            "core/context/context_manager.py",
            "core/context/tokenizer.py",
            "core/context/summarizer.py",
            "core/context/file_ranker.py",
            "core/context/context_builder.py",
        ],
        bonus=[
            "core/context/file_scorer.py",  # équivalent de file_ranker
        ],
    ),
    BlocSpec(
        number=7,
        name="Memory System",
        priority=2,
        expected=[
            "memory/short_term.py",
            "memory/long_term.py",
            "memory/embeddings.py",
            "memory/vector_store.py",
            "memory/retrieval.py",
        ],
    ),
    BlocSpec(
        number=8,
        name="Project Indexer",
        priority=3,
        expected=[
            "core/indexer/scanner.py",
            "core/indexer/analyzer.py",
            "core/indexer/dependency_mapper.py",
            "core/indexer/architecture_generator.py",
            "core/indexer/project_summary.py",
        ],
    ),
    BlocSpec(
        number=9,
        name="Prompt System",
        priority=3,
        expected=[
            "prompts/",
            "core/prompt_manager.py",  # ou équivalent
        ],
    ),
    BlocSpec(
        number=10,
        name="Sandbox & Security",
        priority=2,
        expected=[
            "sandbox/sandbox_manager.py",
            "sandbox/command_filter.py",
            "sandbox/path_guard.py",
            "sandbox/permissions.py",
            "sandbox/process_isolation.py",
            "sandbox/security_rules.py",
        ],
        bonus=[
            "sandbox/manager.py",  # version simplifiée actuelle
            "tools/shell/shell_security.py",
        ],
    ),
    BlocSpec(
        number=11,
        name="Plugin System",
        priority=4,
        expected=[
            "plugins/loader.py",
            "plugins/plugin_base.py",
            "plugins/registry.py",
            "plugins/discovery.py",
        ],
    ),
    BlocSpec(
        number=12,
        name="Logs & Telemetry",
        priority=3,
        expected=[
            "core/telemetry/",
            "logs/",
        ],
        bonus=[
            "core/logger.py",
        ],
    ),
    BlocSpec(
        number=13,
        name="Autonomous Runtime",
        priority=3,
        expected=[
            "core/runtime/autonomous_loop.py",
            "core/runtime/task_queue.py",
            "core/runtime/execution_graph.py",
            "core/runtime/checkpoint_manager.py",
            "core/runtime/recovery.py",
        ],
        bonus=[
            "agents/autonomous/",  # version simplifiée actuelle
        ],
    ),
    BlocSpec(
        number=14,
        name="Advanced TUI",
        priority=4,
        expected=[
            "cli/tui/dashboard.py",
            "cli/tui/file_tree.py",
            "cli/tui/chat_panel.py",
            "cli/tui/logs_panel.py",
            "cli/tui/task_panel.py",
        ],
    ),
    BlocSpec(
        number=15,
        name="Tests & Quality",
        priority=2,
        expected=[
            "tests/",
            "tests/unit/",
            "tests/e2e/",
            "pytest.ini",
            "pyproject.toml",
        ],
        bonus=[
            ".github/workflows/",
        ],
    ),
    BlocSpec(
        number=16,
        name="Plugin Ecosystem",
        priority=5,
        expected=["plugins/core/", "plugins/examples/"],
    ),
    BlocSpec(
        number=17,
        name="Performance",
        priority=4,
        expected=[
            "core/performance/cache_manager.py",
            "core/performance/task_scheduler.py",
            "core/performance/worker_pool.py",
            "core/performance/profiler.py",
        ],
    ),
    BlocSpec(
        number=18,
        name="Production & Deployment",
        priority=4,
        expected=[
            "deployment/docker/",
            "Dockerfile",
            "docker-compose.yml",
        ],
    ),
    BlocSpec(
        number=19,
        name="Self-Improving Agent",
        priority=5,
        expected=[
            "core/autonomy/self_improver.py",
            "core/autonomy/strategy_engine.py",
            "core/autonomy/reflection_loop.py",
            "core/autonomy/goal_manager.py",
        ],
    ),
    BlocSpec(
        number=20,
        name="Final Integration",
        priority=3,
        expected=[
            "core/runtime.py",
            "core/orchestrator.py",
            "core/di_container.py",
        ],
    ),
    BlocSpec(
        number=21,
        name="DX & CLI UX",
        priority=4,
        expected=[
            "cli/dx/input_handler.py",
            "cli/dx/autocomplete.py",
            "cli/dx/history_manager.py",
        ],
    ),
    BlocSpec(
        number=22,
        name="Knowledge System (RAG)",
        priority=4,
        expected=[
            "core/knowledge/retriever.py",
            "core/knowledge/index_builder.py",
            "core/knowledge/chunker.py",
            "core/knowledge/reranker.py",
        ],
    ),
    BlocSpec(
        number=23,
        name="Tool Intelligence",
        priority=4,
        expected=[
            "core/tool_intelligence/tool_selector.py",
            "core/tool_intelligence/tool_planner.py",
            "core/tool_intelligence/tool_graph.py",
        ],
    ),
    BlocSpec(
        number=24,
        name="Packaging",
        priority=3,
        expected=[
            "pyproject.toml",
            "setup.cfg",
        ],
        bonus=[
            "MANIFEST.in",
        ],
    ),
    BlocSpec(
        number=25,
        name="Config & Profiles",
        priority=3,
        expected=[
            "core/config/",
            ".forgecode/config.yaml",
        ],
        bonus=[
            ".env.dev",
            ".env.prod",
            ".env.test",
        ],
    ),
    BlocSpec(
        number=26,
        name="Workflow System",
        priority=5,
        expected=[
            "core/workflows/workflow_engine.py",
            "core/workflows/parser.py",
            "core/workflows/executor.py",
        ],
    ),
    BlocSpec(
        number=27,
        name="Error Recovery",
        priority=3,
        expected=[
            "core/recovery/error_handler.py",
            "core/recovery/root_cause_analyzer.py",
            "core/recovery/retry_engine.py",
            "core/recovery/rollback_manager.py",
        ],
        bonus=[
            "agents/orchestrator/executor/errors/",
            "agents/orchestrator/executor/retry/",
        ],
    ),
    BlocSpec(
        number=28,
        name="Collaboration",
        priority=5,
        expected=[
            "core/collaboration/session_manager.py",
            "core/collaboration/state_sync.py",
        ],
    ),
    BlocSpec(
        number=29,
        name="Telemetry avancée",
        priority=5,
        expected=[
            "core/analytics/metrics.py",
            "core/analytics/collector.py",
            "core/analytics/analyzer.py",
        ],
    ),
    BlocSpec(
        number=30,
        name="Productization",
        priority=4,
        expected=[
            "product/onboarding/",
            "product/wizard/",
            "product/docs/",
        ],
    ),
]


# ============================================================================
# AUDIT LOGIC
# ============================================================================

@dataclass
class BlocResult:
    spec: BlocSpec
    present: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    bonus_present: list[str] = field(default_factory=list)

    @property
    def progress(self) -> int:
        total = len(self.spec.expected)
        if total == 0:
            return 0
        return int(len(self.present) / total * 100)

    @property
    def status(self) -> str:
        p = self.progress
        if p == 0:
            return "❌ Manquant"
        if p < 50:
            return "🔴 Embryonnaire"
        if p < 80:
            return "🟡 Partiel"
        if p < 100:
            return "🟢 Presque"
        return "✅ Terminé"


def check_path(rel_path: str) -> bool:
    """Vérifie si un chemin (fichier ou dossier) existe dans le projet."""
    target = ROOT / rel_path.rstrip("/")
    return target.exists()


def audit_bloc(spec: BlocSpec) -> BlocResult:
    result = BlocResult(spec=spec)
    for path in spec.expected:
        if check_path(path):
            result.present.append(path)
        else:
            result.missing.append(path)
    for path in spec.bonus:
        if check_path(path):
            result.bonus_present.append(path)
    return result


def count_files(path_str: str) -> int:
    """Compte le nombre de fichiers .py dans un dossier (récursif)."""
    target = ROOT / path_str.rstrip("/")
    if not target.exists():
        return 0
    if target.is_file():
        return 1
    return sum(1 for _ in target.rglob("*.py"))


# ============================================================================
# RAPPORT
# ============================================================================

def generate_report(results: list[BlocResult]) -> str:
    lines: list[str] = []

    lines.append("# 🔍 Audit ForgeCode — Rapport complet\n")
    lines.append(f"**Date** : auto-généré")
    lines.append(f"**Racine** : `{ROOT}`\n")
    lines.append("---\n")

    # --- Synthèse ---
    total_blocs = len(results)
    finished = sum(1 for r in results if r.progress == 100)
    partial = sum(1 for r in results if 0 < r.progress < 100)
    missing = sum(1 for r in results if r.progress == 0)
    overall = int(sum(r.progress for r in results) / total_blocs)

    lines.append("## 📊 Synthèse\n")
    lines.append(f"| Métrique | Valeur |")
    lines.append(f"|----------|--------|")
    lines.append(f"| Blocs terminés | **{finished}** / {total_blocs} |")
    lines.append(f"| Blocs partiels | {partial} |")
    lines.append(f"| Blocs manquants | {missing} |")
    lines.append(f"| **Score global** | **{overall}%** |\n")

    # --- Vue par bloc ---
    lines.append("---\n")
    lines.append("## 📋 Détail par bloc\n")
    lines.append("| # | Bloc | Priorité | Progression | Statut |")
    lines.append("|---|------|----------|-------------|--------|")
    for r in results:
        lines.append(
            f"| {r.spec.number} | {r.spec.name} | P{r.spec.priority} "
            f"| {r.progress}% | {r.status} |"
        )
    lines.append("")

    # --- Détail manquant par bloc ---
    lines.append("---\n")
    lines.append("## ❌ Ce qui manque (par bloc)\n")
    for r in results:
        if not r.missing:
            continue
        lines.append(f"### Bloc {r.spec.number} — {r.spec.name}\n")
        lines.append(f"**Statut** : {r.status} ({r.progress}%)\n")
        lines.append("**Présents** :")
        for p in r.present:
            n = count_files(p)
            lines.append(f"- ✅ `{p}` ({n} fichiers .py)")
        if not r.present:
            lines.append("- _(aucun)_")
        lines.append("\n**Manquants** :")
        for m in r.missing:
            lines.append(f"- ❌ `{m}`")
        if r.bonus_present:
            lines.append("\n**Bonus trouvés** :")
            for b in r.bonus_present:
                lines.append(f"- 🎁 `{b}`")
        lines.append("")

    # --- Roadmap par priorité ---
    lines.append("---\n")
    lines.append("## 🗺️ Roadmap priorisée\n")

    for priority in [1, 2, 3, 4, 5]:
        pr_blocs = [r for r in results if r.spec.priority == priority]
        if not pr_blocs:
            continue

        label = {
            1: "🔴 PRIORITÉ 1 — Fondations critiques",
            2: "🟠 PRIORITÉ 2 — Cœur fonctionnel",
            3: "🟡 PRIORITÉ 3 — Consolidation",
            4: "🟢 PRIORITÉ 4 — Bonus avancé",
            5: "⚪ PRIORITÉ 5 — Nice-to-have",
        }[priority]

        lines.append(f"### {label}\n")
        for r in pr_blocs:
            lines.append(f"- **Bloc {r.spec.number}** — {r.spec.name} : {r.progress}% {r.status}")
        lines.append("")

    # --- Recommandations ---
    lines.append("---\n")
    lines.append("## 🎯 Recommandations\n")

    # Blocs à finir en priorité
    to_finish = [
        r for r in results
        if 0 < r.progress < 100 and r.spec.priority <= 2
    ]
    if to_finish:
        lines.append("### Blocs à finir en priorité (haute valeur)\n")
        for r in to_finish:
            lines.append(f"- **Bloc {r.spec.number} — {r.spec.name}** ({r.progress}%)")
            lines.append(f"  Manque : {', '.join(f'`{m}`' for m in r.missing)}")
        lines.append("")

    # Blocs à démarrer
    to_start = [r for r in results if r.progress == 0 and r.spec.priority <= 3]
    if to_start:
        lines.append("### Blocs à démarrer (priorité ≤ 3)\n")
        for r in to_start:
            lines.append(f"- **Bloc {r.spec.number} — {r.spec.name}** (P{r.spec.priority})")
        lines.append("")

    lines.append("---\n")
    lines.append("_Rapport généré automatiquement par `audit_project.py`._\n")

    return "\n".join(lines)


# ============================================================================
# MAIN
# ============================================================================

def main() -> None:
    print("🔍 Audit ForgeCode en cours...\n")

    results = [audit_bloc(spec) for spec in BLOCS]

    # Affichage console
    for r in results:
        bar_len = 20
        filled = int(r.progress / 100 * bar_len)
        bar = "█" * filled + "░" * (bar_len - filled)
        print(f"Bloc {r.spec.number:2d} | {bar} | {r.progress:3d}% | {r.spec.name}")

    print()

    # Génération du rapport
    report = generate_report(results)
    out = ROOT / "audit_report.md"
    out.write_text(report, encoding="utf-8")

    print(f"✅ Rapport généré : {out}\n")

    # Résumé
    total = len(results)
    finished = sum(1 for r in results if r.progress == 100)
    overall = int(sum(r.progress for r in results) / total)
    print(f"📊 Score global : {overall}%")
    print(f"📦 Blocs terminés : {finished}/{total}")


if __name__ == "__main__":
    main()
