# tests/agents/specialized/planner/validators/edit/test_web_tools.py

"""Tests pour validators/edit/web_tools.py."""

from __future__ import annotations

import pytest

from agents.specialized.planner.validators.edit.web_tools import (
    validate_scrape_url,
    validate_search_web,
)


class TestSearchWeb:
    def test_basic(self):
        result = validate_search_web({"query": "hello"})
        
        assert result["type"] == "edit"
        assert result["tool"] == "search_web"
        assert result["query"] == "hello"
    
    def test_missing_query(self):
        result = validate_search_web({})
        
        assert result["query"] == ""


class TestScrapeUrl:
    def test_basic(self):
        result = validate_scrape_url({"url": "https://example.com"})
        
        assert result["type"] == "edit"
        assert result["tool"] == "scrape_url"
        assert result["url"] == "https://example.com"
    
    def test_missing_url(self):
        result = validate_scrape_url({})
        
        assert result["url"] == ""