# scripts/e2e/catalog.py

"""Test catalog: categories and per-test instructions.

Instructions are written WITHOUT the `workspace/` prefix. The
sandbox root IS `workspace/`, so paths are relative to it.
Including `workspace/` in the instruction makes the LLM generate
`workspace/workspace/...` paths (double-prefix bug).
"""

from __future__ import annotations

from typing import Dict, List, Tuple

CATEGORIES = (
    "filesystem",
    "ast",
    "patch",
    "project",
    "shell",
    "web",
    "git",
    "autonomous",
    "system",
    "slash",
)


def get_tests() -> Dict[str, List[Tuple[str, str]]]:
    """Return the full test catalog: {category: [(name, instruction), ...]}."""
    return {
        "filesystem": [
            ("Read hello.py", "Read the file hello.py and show its content"),
            ("Write test.txt", 'Write a new file test.txt with the content "Hello ForgeCode!"'),
            ("Append to test.txt", 'Append "This is a new line" to test.txt'),
            ("List files", "List all files in the workspace directory"),
            ("Search in files", 'Search for "greet" in hello.py'),
            ("Create directory", "Create a directory src and a file src/main.py"),
            ("Delete file", "Delete test.txt"),
            ("Check file exists", "Check if hello.py exists"),
        ],
        "ast": [
            ("Extract functions", "Extract all functions from hello.py"),
            ("Find symbol", "Find symbol 'greet' in the workspace"),
            ("Rename function", "Rename function 'greet' to 'say_hello' in hello.py"),
            ("Map codebase", "Map the codebase structure of the workspace"),
            ("Edit function", "Edit the greet function in hello.py to use f-string and add an exclamation point"),
        ],
        "patch": [
            ("Generate patch", "Generate a patch to change the greet function in hello.py to use f-string"),
            ("Apply patch", "Modify the greet function in hello.py to add an exclamation point at the end of the greeting (e.g. 'Hello, World!'), then apply the change using apply_patch"),
        ],
        "project": [
            ("Summarize project", "Summarize the project structure in the workspace"),
            ("Analyze dependencies", "Analyze dependencies in the workspace"),
            ("Generate architecture", "Generate architecture diagram of the workspace"),
            ("Find Python files", "Find all Python files in the workspace"),
        ],
        "shell": [
            ("Run ls", "Run the command 'ls -la' in the workspace"),
            ("List processes", "List all running processes"),
            ("Check command safety", "Check if command 'rm -rf /' is safe to run"),
            ("Run Python", 'Run the command \'python -c "print(\\"Hello\\")"\''),
        ],
        "web": [
            ("Search web", 'Search the web for "Python best practices 2024"'),
            ("Scrape URL", "Scrape the content from https://docs.python.org/3/"),
        ],
        "git": [
            ("Git status", "Show git status of the workspace"),
            ("Git diff", "Show git diff of the workspace"),
        ],
        "autonomous": [
            ("Create factorial with tests", "Create a Python function that calculates factorial with tests, then fix errors if tests fail"),
            ("Improve greet function", "Improve the greet function in hello.py to use f-string and add an exclamation point"),
        ],
        "system": [
            ("Run tests", "Run tests in the workspace"),
            ("Check pytest", "Check if pytest is installed"),
        ],
        "slash": [
            ("Help", "/help"),
            ("Files", "/files"),
            ("Context", "/context"),
            ("Models", "/models"),
            ("Memory", "/memory"),
            ("Plan", "/plan"),
            ("Clear", "/clear"),
        ],
    }
