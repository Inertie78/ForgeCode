# tests/tools/system/extract_to_file/test_args.py

"""Tests des arguments ExtractToFileArgs."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from forgecode.tools.system.extract_to_file.args import ExtractToFileArgs


# ============================================================================
# DÉFAUTS ET VALIDATION
# ============================================================================


class TestDefaults:
    def test_minimal_valid(self):
        args = ExtractToFileArgs(
            source="monolith.py",
            target="models.py",
            instructions="Extract the User class",
        )
        assert args.source == "monolith.py"
        assert args.target == "models.py"
        assert args.instructions == "Extract the User class"
        assert args.language == "python"
        assert args.max_output == 16000

    def test_custom_language(self):
        args = ExtractToFileArgs(
            source="a.js",
            target="b.js",
            instructions="Extract the Foo class",
            language="javascript",
        )
        assert args.language == "javascript"

    def test_custom_max_output(self):
        args = ExtractToFileArgs(
            source="a.py",
            target="b.py",
            instructions="Extract",
            max_output=1000,
        )
        assert args.max_output == 1000


class TestRequiredFields:
    def test_missing_source(self):
        with pytest.raises(ValidationError):
            ExtractToFileArgs(  # type: ignore[call-arg]
                target="models.py",
                instructions="Extract",
            )

    def test_missing_target(self):
        with pytest.raises(ValidationError):
            ExtractToFileArgs(  # type: ignore[call-arg]
                source="monolith.py",
                instructions="Extract",
            )

    def test_missing_instructions(self):
        with pytest.raises(ValidationError):
            ExtractToFileArgs(  # type: ignore[call-arg]
                source="monolith.py",
                target="models.py",
            )

    def test_empty_source(self):
        with pytest.raises(ValidationError):
            ExtractToFileArgs(
                source="",
                target="models.py",
                instructions="Extract",
            )

    def test_empty_instructions(self):
        with pytest.raises(ValidationError):
            ExtractToFileArgs(
                source="monolith.py",
                target="models.py",
                instructions="",
            )


class TestSourceTargetDiffer:
    def test_same_path_rejected(self):
        with pytest.raises(ValidationError) as exc:
            ExtractToFileArgs(
                source="same.py",
                target="same.py",
                instructions="Extract",
            )
        assert "different" in str(exc.value).lower()

    def test_different_paths_accepted(self):
        args = ExtractToFileArgs(
            source="a.py",
            target="b.py",
            instructions="Extract",
        )
        assert args.source != args.target


class TestBounds:
    def test_max_output_zero_rejected(self):
        with pytest.raises(ValidationError):
            ExtractToFileArgs(
                source="a.py",
                target="b.py",
                instructions="Extract",
                max_output=0,
            )

    def test_max_output_negative_rejected(self):
        with pytest.raises(ValidationError):
            ExtractToFileArgs(
                source="a.py",
                target="b.py",
                instructions="Extract",
                max_output=-1,
            )
