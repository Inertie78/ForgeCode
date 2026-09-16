# tools/patch/apply_patch/constants.py

from __future__ import annotations

import re

# ---------------------------------------------------------------------------
# TIMEOUT / COMMAND
# ---------------------------------------------------------------------------

PATCH_TIMEOUT_SECONDS = 30

PATCH_BASE_COMMAND: tuple[str, ...] = (
    "patch",
    "--batch",
    "--forward",
    "--reject-file=-",
    "-p0",
)

PATCH_TEMP_PREFIX = "forgecode_patch_"
PATCH_TEMP_SUFFIX = ".patch"

# ---------------------------------------------------------------------------
# REGEX
# ---------------------------------------------------------------------------

HUNK_HEADER_PATTERN = re.compile(
    r"^@@ "
    r"-(\d+)(?:,(\d+))? "
    r"\+(\d+)(?:,(\d+))?"
    r" @@(?: .*)?$"
)

# ---------------------------------------------------------------------------
# TOKENS
# ---------------------------------------------------------------------------

NO_NEWLINE_MARKER = r"\ No newline at end of file"
DEV_NULL = "/dev/null"

FILE_HEADER_OLD = "--- "
FILE_HEADER_NEW = "+++ "
HUNK_HEADER_PREFIX = "@@ "

# ---------------------------------------------------------------------------
# LOG
# ---------------------------------------------------------------------------

LOG_TOOL_NAME = "apply_patch"
