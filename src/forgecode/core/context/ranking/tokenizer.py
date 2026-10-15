# core/context/ranking/tokenizer.py

"""Code-aware tokenizer for lexical/semantic ranking.

Turns raw source text into a list of lowercase search terms.
Designed for BM25 and future semantic rankers: it favors recall
(keeps structural keywords, string literals, comments) and lets
the ranking score sort out noise.

Design rules:
- lowercase everything
- split on whitespace, punctuation, and underscores
- split CamelCase boundaries (getUserName -> get, user, name)
- keep pure-digit tokens (42, 404, 200 are meaningful)
- drop tokens of length < 2 (a, x, i are noise)
- keep Python keywords (def, class, self, return) — structural
- no NLP stopword removal (counterproductive on code)
- no stemming (get, getter, getting are distinct in code)

The function is pure and stateless: same input always yields the
same output, in the same order. It never raises on any string.
"""

from __future__ import annotations

import re

# Split on whitespace, non-word characters, and underscores.
# \W matches anything not [A-Za-z0-9_], so this also splits on
# dots, slashes, quotes, etc. Underscores are explicitly added
# because \W does NOT match them (they're word chars in regex).
_SPLIT_RE = re.compile(r"[\s\W_]+")

# CamelCase boundaries. Two cases to catch:
#   1. lowercase/digit -> uppercase: "getUser" -> "get|User"
#   2. uppercase -> uppercase+lowercase: "HTTPServer" -> "HTTP|Server"
# We do NOT split "HTTP" into "H|T|T|P".
_CAMEL_RE = re.compile(
    r"(?<=[a-z0-9])(?=[A-Z])"      # fooBar  -> foo|Bar
    r"|(?<=[A-Z])(?=[A-Z][a-z])"   # HTTPServer -> HTTP|Server
)

_MIN_TOKEN_LEN: int = 2


def tokenize_code(text: str) -> list[str]:
    """Tokenize source text into lowercase search terms.

    Args:
        text: Raw source (may include code, strings, comments).
            Any string is accepted; never raises.

    Returns:
        List of lowercase tokens, in order of appearance.
        Duplicates are preserved (BM25 needs term frequencies).
        Empty list if the input contains no usable tokens.
    """
    if not text:
        return []

    # 1. Split on whitespace / punctuation / underscores.
    #    This also handles snake_case: "user_id" -> "user", "id".
    chunks = _SPLIT_RE.split(text)

    tokens: list[str] = []
    for chunk in chunks:
        if not chunk:
            continue
        # 2. Split CamelCase boundaries within each chunk.
        for part in _CAMEL_RE.split(chunk):
            if not part:
                continue
            lowered = part.lower()
            # 3. Drop tokens shorter than _MIN_TOKEN_LEN.
            if len(lowered) >= _MIN_TOKEN_LEN:
                tokens.append(lowered)

    return tokens
