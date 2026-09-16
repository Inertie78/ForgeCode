# tests/agents/orchestrator/handlers/edit/test_registry.py

"""
Tests unitaires pour registry.
"""

from __future__ import annotations

from agents.orchestrator.handlers.edit.registry import (
    get_edit_handler,
    list_edit_tools,
)


# ---------------------------------------------------------------------------
# GET HANDLER
# ---------------------------------------------------------------------------

class TestGetEditHandler:
    """Tests pour get_edit_handler."""
    
    def test_known_tool(self):
        """Retourne un handler pour un tool connu."""
        handler = get_edit_handler("write_file")
        
        assert handler is not None
        assert handler.tool_name == "write_file"
    
    def test_all_15_tools(self):
        """Tous les 15 tools sont disponibles."""
        expected = {
            "delete_file",
            "create_directory",
            "write_file",
            "generate_patch_from_instructions",
            "edit_file",
            "append_file",
            "summarize_project",
            "search_web",
            "scrape_url",
            "analyze_dependencies",
            "generate_architecture",
            "find_symbol",
            "file_exists",
            "git_status",
            "git_diff",
        }
        
        for tool in expected:
            handler = get_edit_handler(tool)
            assert handler is not None, f"Missing: {tool}"
    
    def test_unknown_tool(self):
        """Retourne None pour un tool inconnu."""
        handler = get_edit_handler("unknown_tool")
        
        assert handler is None


# ---------------------------------------------------------------------------
# LIST TOOLS
# ---------------------------------------------------------------------------

class TestListEditTools:
    """Tests pour list_edit_tools."""
    
    def test_returns_15_tools(self):
        """Retourne 15 tools."""
        tools = list_edit_tools()
        
        assert len(tools) == 15
    
    def test_sorted(self):
        """La liste est triée."""
        tools = list_edit_tools()
        
        assert tools == sorted(tools)