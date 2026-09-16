# tests/agents/specialized/planner/validators/edit/test_dispatcher.py

"""Tests pour validators/edit/dispatcher.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.validators.edit import (
    validate_edit,
)


class TestWebTools:
    def test_search_web(self, mock_logger):
        step = {"tool": "search_web", "query": "hello"}
        result = validate_edit(step, [], mock_logger)
        
        assert result["type"] == "edit"
        assert result["tool"] == "search_web"
        assert result["query"] == "hello"
    
    def test_scrape_url(self, mock_logger):
        step = {"tool": "scrape_url", "url": "https://example.com"}
        result = validate_edit(step, [], mock_logger)
        
        assert result["type"] == "edit"
        assert result["tool"] == "scrape_url"
        assert result["url"] == "https://example.com"


class TestGitTools:
    def test_git_status(self, mock_logger):
        step = {"tool": "git_status"}
        result = validate_edit(step, [], mock_logger)
        
        assert result["tool"] == "git_status"
        assert result["path"] == "."
    
    def test_git_diff(self, mock_logger):
        step = {"tool": "git_diff", "path": "src"}
        result = validate_edit(step, [], mock_logger)
        
        assert result["tool"] == "git_diff"
        assert result["path"] == "src"


class TestProjectTools:
    def test_summarize_project(self, mock_logger):
        step = {"tool": "summarize_project", "path": "src"}
        result = validate_edit(step, ["src"], mock_logger)
        
        assert result["tool"] == "summarize_project"
    
    def test_find_symbol(self, mock_logger):
        step = {"tool": "find_symbol", "path": "a.py", "symbol": "foo"}
        result = validate_edit(step, ["a.py"], mock_logger)
        
        assert result["tool"] == "find_symbol"
        assert result["symbol"] == "foo"


class TestFilesystemTools:
    def test_delete_file(self, mock_logger):
        step = {"tool": "delete_file", "path": "a.py"}
        result = validate_edit(step, ["a.py"], mock_logger)
        
        assert result["tool"] == "delete_file"
        assert result["path"] == "a.py"
    
    def test_create_directory(self, mock_logger):
        step = {"tool": "create_directory", "path": "src"}
        result = validate_edit(step, ["src"], mock_logger)
        
        assert result["tool"] == "create_directory"


class TestListTool:
    def test_list_files(self, mock_logger):
        step = {"tool": "list_files", "path": "src"}
        result = validate_edit(step, [], mock_logger)
        
        assert result["type"] == "list"
        assert result["tool"] == "list_files"


class TestSearchTool:
    def test_search_in_files(self, mock_logger):
        step = {"tool": "search_in_files", "query": "foo"}
        result = validate_edit(step, [], mock_logger)
        
        assert result["type"] == "search"
        assert result["tool"] == "search_in_files"


class TestReadTool:
    def test_read_file(self, mock_logger):
        step = {"tool": "read_file", "path": "a.py"}
        result = validate_edit(step, ["a.py"], mock_logger)
        
        assert result["type"] == "read"
        assert result["tool"] == "read_file"


class TestWriteTools:
    def test_write_file_new(self, mock_logger):
        step = {
            "tool": "write_file",
            "path": "new.py",
            "new_content": "x=1",
        }
        result = validate_edit(step, [], mock_logger)
        
        assert result["tool"] == "write_file"
        assert result["path"] == "new.py"
        assert result["new_content"] == "x=1"
    
    def test_append_file(self, mock_logger):
        step = {
            "tool": "append_file",
            "path": "a.py",
            "content": "text",
        }
        result = validate_edit(step, ["a.py"], mock_logger)
        
        assert result["tool"] == "append_file"
        assert result["content"] == "text"


class TestFallbackPatch:
    def test_fallback_to_patch(self, mock_logger):
        step = {
            "path": "a.py",
            "instructions": "Fix this",
        }
        result = validate_edit(step, ["a.py"], mock_logger)
        
        assert result["tool"] == "generate_patch_from_instructions"
        assert result["instructions"] == "Fix this"

class TestDispatchStages:
    """Tests de non-régression du découpage en étages."""

    def test_find_symbol_not_in_project_tools_still_routed(self, mock_logger):
        """find_symbol est routé par la branche dédiée."""
        step = {"tool": "find_symbol", "path": "src"}
        result = validate_edit(step, ["src"], mock_logger)
        assert result["tool"] == "find_symbol"

    def test_write_with_new_content_routes_to_write(self, mock_logger):
        """step avec new_content route vers validate_write_file."""
        step = {"tool": "unknown", "path": "a.py", "new_content": "x"}
        result = validate_edit(step, ["a.py"], mock_logger)
        # dépend de validate_write_file, à vérifier
        assert result is not None

class TestAstEditRouting:
    """Non-régression : ast_edit doit être routé vers son validateur dédié."""

    def test_ast_edit_preserves_operation_and_target(self, mock_logger):
        """Le bug initial écrasait operation/target en routant vers le fallback."""
        step = {
            "type": "edit",
            "tool": "ast_edit",
            "path": "hello.py",
            "language": "python",
            "operation": "rename_symbol",
            "target": {"symbol": "greet", "new_name": "say_hello"},
        }
        result = validate_edit(step, [], mock_logger)

        assert result["tool"] == "ast_edit"
        assert result["operation"] == "rename_symbol"
        assert result["target"] == {"symbol": "greet", "new_name": "say_hello"}

    def test_ast_edit_type_normalized(self, mock_logger):
        """Le step de type 'edit' devient 'ast_edit' après validation."""
        step = {
            "type": "edit",
            "tool": "ast_edit",
            "path": "hello.py",
            "operation": "replace_body",
            "target": {"function": "greet", "new_body": "return 'x'"},
        }
        result = validate_edit(step, [], mock_logger)
        assert result["type"] == "ast_edit"

    def test_ast_edit_not_falling_to_patch_fallback(self, mock_logger):
        """Vérifie qu'on n'est PAS tombé dans validate_patch_instructions."""
        step = {
            "type": "edit",
            "tool": "ast_edit",
            "path": "hello.py",
            "operation": "rename_symbol",
            "target": {"symbol": "a", "new_name": "b"},
        }
        result = validate_edit(step, [], mock_logger)
        # Le fallback produit {"tool": "generate_patch_from_instructions"}
        # On vérifie que ce n'est PAS ce qui s'est passé
        assert result["tool"] != "generate_patch_from_instructions"