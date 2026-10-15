# tests/core/test_file_scorer.py

from forgecode.core.context.file_scorer import FileScorer


def test_file_scorer():
    s = FileScorer()
    files = ["a.py", "notes.txt"]
    scored = s.score(files, ".", "a")

    assert any("a.py" in f for f, _ in scored)
