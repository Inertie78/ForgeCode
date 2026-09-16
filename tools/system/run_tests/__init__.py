# tools/system/run_tests/__init__.py

"""Package run_tests — lance pytest et résume le rapport JUnit XML."""

from .args import RunTestsArgs
from .tool import RunTestsTool

__all__ = ["RunTestsTool", "RunTestsArgs"]
