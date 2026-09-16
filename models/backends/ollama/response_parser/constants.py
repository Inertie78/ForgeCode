# models/backends/ollama/response_parser/constants.py

from __future__ import annotations

# Tokens spéciaux fréquemment renvoyés par les modèles
# lorsqu'ils exposent directement leur template de chat.
SPECIAL_TOKENS: tuple[str, ...] = (
    "<|im_end|>",
    "<|im_start|>",
    "<|endoftext|>",
    "<|eot_id|>",
    "<|start_header_id|>",
    "<|end_header_id|>",
    "<|assistant|>",
    "<|user|>",
    "<|system|>",
)

# Clés de prompt tokens (dans l'ordre de priorité)
PROMPT_TOKEN_KEYS: tuple[str, ...] = (
    "prompt_eval_count",
    "prompt_tokens",
)

# Clés de completion tokens
COMPLETION_TOKEN_KEYS: tuple[str, ...] = (
    "eval_count",
    "completion_tokens",
)

# Clés de context window
CONTEXT_WINDOW_KEYS: tuple[str, ...] = (
    "context_window",
    "context_length",
    "num_ctx",
)
