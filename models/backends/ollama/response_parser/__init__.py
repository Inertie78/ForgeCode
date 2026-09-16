# models/backends/ollama/response_parser/__init__.py

"""
Package response_parser.

Parsing des réponses Ollama.
Remplace l'ancien module `response_parser.py`.

API publique :
    OllamaResponseParser
"""

from .parser import OllamaResponseParser

__all__ = ["OllamaResponseParser"]
