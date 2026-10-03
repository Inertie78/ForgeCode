# tests/agents/orchestrator/patch_pipeline/test_applier_validators.py

from pathlib import Path

from forgecode.agents.orchestrator.patch_pipeline import meta as meta_utils
from forgecode.agents.orchestrator.patch_pipeline.applier.validators import (
    normalize_or_fail,
    validate_preconditions,
    verify_source_hash,
    verify_target_hash,
)
from forgecode.agents.orchestrator.patch_pipeline.hasher import hash_file

from .conftest import FakeContext


class TestValidatePreconditions:
    def test_all_ok(self, workspace: Path):
        target = workspace / "target.py"
        ctx = FakeContext(workspace_root=workspace)
        meta = meta_utils.new_meta()
        meta["resolved_path"] = str(target)
        meta["source_hash"] = "s"
        meta["target_hash"] = "t"

        result = validate_preconditions("patch", ctx, meta)
        assert result == workspace.resolve()

    def test_empty_patch(self, workspace: Path):
        ctx = FakeContext(workspace_root=workspace)
        meta = meta_utils.new_meta()
        assert validate_preconditions("", ctx, meta) is None
        assert meta["last_error"] == "Empty patch"

    def test_no_workspace(self, workspace: Path):
        ctx = FakeContext(workspace_root=None)
        meta = meta_utils.new_meta()
        assert validate_preconditions("patch", ctx, meta) is None
        assert "Workspace root" in meta["last_error"]

    def test_no_resolved_path(self, workspace: Path):
        ctx = FakeContext(workspace_root=workspace)
        meta = meta_utils.new_meta()
        assert validate_preconditions("patch", ctx, meta) is None

    def test_target_missing(self, workspace: Path):
        ctx = FakeContext(workspace_root=workspace)
        meta = meta_utils.new_meta()
        meta["resolved_path"] = str(workspace / "nope.py")
        assert validate_preconditions("patch", ctx, meta) is None

    def test_no_source_hash(self, workspace: Path):
        target = workspace / "target.py"
        ctx = FakeContext(workspace_root=workspace)
        meta = meta_utils.new_meta()
        meta["resolved_path"] = str(target)
        meta["target_hash"] = "t"
        assert validate_preconditions("patch", ctx, meta) is None
        assert "source_hash" in meta["last_error"]

    def test_no_target_hash(self, workspace: Path):
        target = workspace / "target.py"
        ctx = FakeContext(workspace_root=workspace)
        meta = meta_utils.new_meta()
        meta["resolved_path"] = str(target)
        meta["source_hash"] = "s"
        assert validate_preconditions("patch", ctx, meta) is None
        assert "target_hash" in meta["last_error"]


class TestVerifySourceHash:
    def test_match(self, workspace: Path):
        target = workspace / "target.py"
        expected = hash_file(target)
        meta = meta_utils.new_meta()

        assert verify_source_hash(target, expected, hash_file, meta) is True
        assert meta["actual_source_hash"] == expected
        assert "Source hash verified" in meta["timeline"]

    def test_mismatch(self, workspace: Path):
        target = workspace / "target.py"
        meta = meta_utils.new_meta()

        assert verify_source_hash(target, "wrong", hash_file, meta) is False
        assert "Source changed before apply" in meta["timeline"]


class TestVerifyTargetHash:
    def test_match(self, workspace: Path):
        target = workspace / "target.py"
        expected = hash_file(target)
        meta = meta_utils.new_meta()

        assert verify_target_hash(target, expected, hash_file, meta) is True
        assert "Post-apply verification passed" in meta["timeline"]

    def test_mismatch(self, workspace: Path):
        target = workspace / "target.py"
        meta = meta_utils.new_meta()

        assert verify_target_hash(target, "wrong", hash_file, meta) is False
        assert "Post-apply verification failed" in meta["timeline"]


class TestNormalizeOrFail:
    def test_success(self, workspace: Path):
        patch = "--- target.py\n+++ target.py\n"
        meta = meta_utils.new_meta()
        assert normalize_or_fail(patch, workspace, meta) == patch

    def test_failure(self, workspace: Path):
        outside = Path("/etc/passwd")
        patch = f"--- {outside}\n+++ {outside}\n"
        meta = meta_utils.new_meta()

        assert normalize_or_fail(patch, workspace, meta) is None
        assert "Patch path validation failed" in meta["timeline"]
