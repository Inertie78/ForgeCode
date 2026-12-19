# tools/__init__.py

from .base_tool import Tool, ToolResult

# Patch tools
from .patch import (
    ApplyPatchTool,
    GenerateDiffTool,
    GeneratePatchFromInstructionsTool,
)

# AST tools
from .ast import (
    ASTEditTool,
    SymbolFinderTool,
    RenameSymbolTool,
    ExtractFunctionsTool,
    CodeMapperTool,
)

# Project tools
from .project import (
    SummarizeProjectTool,
    AnalyzeDependenciesTool,
    GenerateArchitectureTool,
    FindSymbolTool,
    ProjectSummaryTool,
    RepoMapTool,
)

# Shell tools
from .shell import (
    ProcessManagerTool,
    ShellSecurityTool,
)

# Web tools
from .web import (
    SearchWebTool,
    ScrapeUrlTool,
)

# System tools
from .system import (
    ReadFileTool,
    WriteFileTool,
    EditFileTool,
    AppendFileTool,
    DeleteFileTool,
    ListFilesTool,
    SearchInFilesTool,
    FileExistsTool,
    CreateDirectoryTool,
    RunCommandTool,
    RunTestsTool,
    RunPylintTool,
    RunXenonTool,
    ExtractToFileTool,
    AutoRefactorTool,
)

# Git tools
from .git import (
    GitCommitTool,
    GitDiffTool,
    GitRevertTool,
    GitStatusTool,
)

__all__ = [
    "Tool",
    "ToolResult",
    "ApplyPatchTool",
    "GenerateDiffTool",
    "GeneratePatchFromInstructionsTool",
    "ASTEditTool",
    "SymbolFinderTool",
    "RenameSymbolTool",
    "ExtractFunctionsTool",
    "CodeMapperTool",
    "SummarizeProjectTool",
    "AnalyzeDependenciesTool",
    "GenerateArchitectureTool",
    "FindSymbolTool",
    "ProcessManagerTool",
    "ShellSecurityTool",
    "SearchWebTool",
    "ScrapeUrlTool",
    "ReadFileTool",
    "WriteFileTool",
    "EditFileTool",
    "AppendFileTool",
    "DeleteFileTool",
    "ListFilesTool",
    "SearchInFilesTool",
    "FileExistsTool",
    "CreateDirectoryTool",
    "RunCommandTool",
    "RunTestsTool",
    "GitCommitTool",
    "GitDiffTool",
    "GitRevertTool",
    "GitStatusTool",
    "RunPylintTool",
    "RunXenonTool",
    "ExtractToFileTool",
    "AutoRefactorTool",
    "ProjectSummaryTool",
    "RepoMapTool",
]
