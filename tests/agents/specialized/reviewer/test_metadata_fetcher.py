# tests/agents/specialized/reviewer/test_metadata_fetcher.py

import json
from pathlib import Path

from forgecode.agents.specialized.reviewer.content_fetcher.metadata_fetcher import (
    fetch_from_metadata,
)

from .conftest import FakeCtx


class TestPatchDict:
    def test_dict_patch_serialized(self):
        ctx = FakeCtx(metadata={"patch": {"a": 1, "b": "x"}})
        r = fetch_from_metadata(ctx)
        assert r is not None
        assert json.loads(r) == {"a": 1, "b": "x"}

    def test_dict_patch_updates_metadata(self):
        original = {"a": 1}
        ctx = FakeCtx(metadata={"patch": original})
        fetch_from_metadata(ctx)
        # metadata.patch n'est pas modifié si déjà dict
        assert ctx.metadata["patch"] == original


class TestPatchString:
    def test_json_string_deserialized(self):
        ctx = FakeCtx(metadata={"patch": '{"a": 1}'})
        r = fetch_from_metadata(ctx)
        assert r is not None
        # Le résultat est un JSON re-sérialisé
        assert json.loads(r) == {"a": 1}

    def test_json_string_updates_metadata(self):
        ctx = FakeCtx(metadata={"patch": '{"a": 1}'})
        fetch_from_metadata(ctx)
        # metadata.patch est mis à jour avec la version désérialisée
        assert isinstance(ctx.metadata["patch"], dict)
        assert ctx.metadata["patch"] == {"a": 1}

    def test_plain_string_returned_as_is(self):
        ctx = FakeCtx(metadata={"patch": "not a json string"})
        r = fetch_from_metadata(ctx)
        assert r == "not a json string"

    def test_invalid_json_string(self):
        ctx = FakeCtx(metadata={"patch": "{invalid json"})
        r = fetch_from_metadata(ctx)
        assert r == "{invalid json"


class TestPatchDiff:
    def test_patch_diff_returned(self):
        ctx = FakeCtx(metadata={"patch_diff": "--- a\n+++ b\n"})
        r = fetch_from_metadata(ctx)
        assert r == "--- a\n+++ b\n"

    def test_patch_diff_is_str(self):
        ctx = FakeCtx(metadata={"patch_diff": 123})
        r = fetch_from_metadata(ctx)
        assert r == "123"


class TestPriority:
    def test_patch_wins_over_diff(self):
        ctx = FakeCtx(metadata={
            "patch": {"x": 1},
            "patch_diff": "diff content",
        })
        r = fetch_from_metadata(ctx)
        assert r is not None
        assert "diff content" not in r


class TestLastWriteFile:
    def test_read_file(self, tmp_path: Path):
        target = tmp_path / "target.py"
        target.write_text("print('hello')\n")

        ctx = FakeCtx(
            metadata={"last_write_file": {"path": "target.py"}},
            workspace_root=str(tmp_path),
        )
        r = fetch_from_metadata(ctx)
        assert r is not None
        assert "print('hello')" in r
        assert "File: target.py" in r

    def test_missing_path(self, tmp_path: Path):
        ctx = FakeCtx(
            metadata={"last_write_file": {}},
            workspace_root=str(tmp_path),
        )
        assert fetch_from_metadata(ctx) is None

    def test_file_does_not_exist(self, tmp_path: Path):
        ctx = FakeCtx(
            metadata={"last_write_file": {"path": "nope.py"}},
            workspace_root=str(tmp_path),
        )
        assert fetch_from_metadata(ctx) is None

    def test_last_write_not_dict(self):
        ctx = FakeCtx(metadata={"last_write_file": "not a dict"})
        assert fetch_from_metadata(ctx) is None


class TestEdgeCases:
    def test_no_metadata(self):
        ctx = FakeCtx()
        assert fetch_from_metadata(ctx) is None

    def test_metadata_not_dict(self):
        ctx = FakeCtx()
        ctx.metadata = "not a dict"  # type: ignore[assignment]
        assert fetch_from_metadata(ctx) is None

    def test_empty_patch_returns_none(self):
        ctx = FakeCtx(metadata={"patch": ""})
        assert fetch_from_metadata(ctx) is None

    def test_none_patch_returns_none(self):
        ctx = FakeCtx(metadata={"patch": None})
        assert fetch_from_metadata(ctx) is None
