# tests/agents/orchestrator/planner_flow/test_steps_cleanup.py

from forgecode.agents.orchestrator.planner_flow.steps_cleanup import (
    deduplicate_file_actions,
)


def test_dedup_preserves_sequential_patches():
    """Les patchs successifs sur le même fichier ne doivent PAS
    être dédupliqués (bug réel sur architecture.dot)."""
    steps = [
        {"type": "edit", "tool": "write_file", "path": "arch.dot",
         "new_content": "digraph {"},
        {"type": "edit", "tool": "generate_patch_from_instructions",
         "path": "arch.dot", "instructions": "add node A"},
        {"type": "edit", "tool": "generate_patch_from_instructions",
         "path": "arch.dot", "instructions": "add node B"},
        {"type": "edit", "tool": "generate_patch_from_instructions",
         "path": "arch.dot", "instructions": "close graph"},
    ]

    result = deduplicate_file_actions(steps)

    assert len(result) == 4, (
        "Les patchs séquentiels ne doivent pas être dédupliqués"
    )


def test_dedup_still_removes_redundant_reads():
    """Les lectures redondantes doivent toujours être dédupliquées."""
    steps = [
        {"type": "read", "tool": "read_file", "path": "hello.py"},
        {"type": "read", "tool": "read_file", "path": "hello.py"},
        {"type": "read", "tool": "read_file", "path": "./hello.py"},  # normalisé
    ]

    result = deduplicate_file_actions(steps)

    assert len(result) == 1


def test_dedup_read_and_list_same_path_are_distinct():
    """read_file et list_files sur le même path = 2 opérations."""
    steps = [
        {"type": "read", "tool": "read_file", "path": "hello.py"},
        {"type": "list", "tool": "list_files", "path": "hello.py"},
    ]

    result = deduplicate_file_actions(steps)

    assert len(result) == 2
