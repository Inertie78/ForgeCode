# models/llama_cpp/response_parser.py

class LlamaCppParser:
    """
    Extrait texte + stats depuis la réponse llama.cpp
    Compatible avec :
    - format text
    - format message
    - format delta
    - format token
    """

    # ---------------------------------------------------------
    # TEXTE FINAL
    # ---------------------------------------------------------
    def parse_text(self, res):
        # Format OpenAI-like
        if "choices" in res:
            choice = res["choices"][0]

            # Format A: {"text": "..."}
            if "text" in choice:
                return choice["text"]

            # Format B: {"message": {"content": "..."}}
            if "message" in choice and "content" in choice["message"]:
                return choice["message"]["content"]

            # Format C: {"delta": {"content": "..."}}
            if "delta" in choice and "content" in choice["delta"]:
                return choice["delta"]["content"]

        # Format D: {"content": "..."} (rare)
        if "content" in res:
            return res["content"]

        # Fallback
        return ""

    # ---------------------------------------------------------
    # STREAMING
    # ---------------------------------------------------------
    def parse_stream_token(self, chunk):
        """
        Extrait un token depuis un chunk de streaming.
        """
        if "choices" in chunk:
            choice = chunk["choices"][0]

            if "delta" in choice and "content" in choice["delta"]:
                return choice["delta"]["content"]

            if "text" in choice:
                return choice["text"]

        if "content" in chunk:
            return chunk["content"]

        return ""

    # ---------------------------------------------------------
    # STATS
    # ---------------------------------------------------------
    def update_stats(self, stats, llm, default_ctx):
        """
        Met à jour les stats de manière robuste.
        llama.cpp ne fournit pas toujours usage.prompt_tokens.
        """
        # llama.cpp expose parfois ces attributs
        prompt_tokens = getattr(llm, "n_past", None)
        completion_tokens = getattr(llm, "n_tokens", None)

        # fallback si None
        prompt_tokens = prompt_tokens or 0
        completion_tokens = completion_tokens or 0

        stats["prompt_tokens"] = prompt_tokens
        stats["completion_tokens"] = completion_tokens
        stats["total_tokens"] = prompt_tokens + completion_tokens

        # n_ctx est un attribut, pas une méthode
        ctx = getattr(llm, "n_ctx", None)
        stats["context_window"] = ctx or default_ctx
