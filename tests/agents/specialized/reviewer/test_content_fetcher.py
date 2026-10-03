# tests/agents/specialized/reviewer/test_content_fetcher.py

import json
from pathlib import Path

from forgecode.agents.specialized.reviewer.content_fetcher import get_review_content

from .conftest import FakeCtx


class TestMetadataPatch:
    def test_dict_patch(self):
        ctx = FakeCtx(metadata={"patch": {"a": 1}})
        r = get_review_content(ctx)
        assert r is not None
        assert json.loads(r) == {"a": 1}

    def test_json_string_patch(self):
        ctx = FakeCtx(metadata={"patch": '{"a": 1}'})
        r = get_review_content(ctx)
        assert r is not None
        assert json.loads(r) == {"a": 1}

    def test_plain_string_patch(self):
        ctx = FakeCtx(metadata={"patch": "not a json string"})
        r = get_review_content(ctx)
        assert r == "not a json string"


class TestMetadataPatchDiff:
    def test_patch_diff(self):
        ctx = FakeCtx(metadata={"patch_diff": "--- a\n+++ b\n"})
        r = get_review_content(ctx)
        assert r == "--- a\n+++ b\n"


class TestLastWriteFile:
    def test_read_from_workspace(self, tmp_path: Path):
        target = tmp_path / "target.py"
        target.write_text("print('hello')\n")

        ctx = FakeCtx(
            metadata={"last_write_file": {"path": "target.py"}},
            workspace_root=str(tmp_path),
        )
        r = get_review_content(ctx)
        assert r is not None
        assert "print('hello')" in r
        assert "File: target.py" in r

    def test_file_missing(self, tmp_path: Path):
        ctx = FakeCtx(
            metadata={"last_write_file": {"path": "nope.py"}},
            workspace_root=str(tmp_path),
        )
        r = get_review_content(ctx)
        assert r is None


class TestFromLastResult:
    def test_write_file(self, tmp_path: Path):
        target = tmp_path / "target.py"
        target.write_text("content\n")

        ctx = FakeCtx(
            last_result=json.dumps({
                "success": True,
                "message": "File written",
                "path": "target.py",
            }),
            workspace_root=str(tmp_path),
        )
        r = get_review_content(ctx)
        assert r is not None
        assert "content" in r

    def test_preview(self):
        ctx = FakeCtx(
            last_result=json.dumps({
                "success": True,
                "preview": "preview content",
                "path": "x.py",
            }),
        )
        r = get_review_content(ctx)
        assert r is not None
        assert "preview content" in r
        assert "File: x.py" in r


class TestFallback:
    def test_string_fallback(self):
        ctx = FakeCtx(last_result="raw string content")
        r = get_review_content(ctx)
        assert r == "raw string content"

    def test_empty(self):
        ctx = FakeCtx()
        assert get_review_content(ctx) is None
