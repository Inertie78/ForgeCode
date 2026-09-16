# models/backends/ollama/ollama_model.py

from __future__ import annotations

from typing import Any, AsyncIterator

import asyncio
import ollama

from core.logger import LoggerManager

from models.core.base import (
    BaseLLM,
    CompletionRequest,
    CompletionResponse,
    EmbeddingsRequest,
    EmbeddingsResponse,
)

from .payload_builder import OllamaPayloadBuilder
from .call_adapter import OllamaCallAdapter
from .response_parser import OllamaResponseParser
from .text_extractor import extract_text_from_response
from .text_cleaner import clean_text


class OllamaLLM(BaseLLM):
    """
    Wrapper Ollama.
    """

    def __init__(self, config):
        super().__init__(config)

        api_url = getattr(config, "api_url", None)
        self.client = ollama.Client(host=api_url) if api_url else ollama.Client()

        self.payloads = OllamaPayloadBuilder()
        self.calls = OllamaCallAdapter()
        self.parser = OllamaResponseParser()
        self.logger = LoggerManager.get_logger(self.__class__.__name__)

    # ---------------------------------------------------------
    # COMPLETION
    # ---------------------------------------------------------

    async def complete(
        self,
        request: CompletionRequest,
    ) -> CompletionResponse:

        payload = self.payloads.build_chat_payload(request, stream=False)

        try:
            res = await self.calls.run_chat(self.client, payload)
            text = extract_text_from_response(res)

            if text:
                self.logger.debug(f"🔧 [OllamaLLM] Extracted text: {text[:200]}...")
            else:
                self.logger.warning("⚠️ [OllamaLLM] No text extracted from response")

            tool_calls = self.parser.parse_tool_calls(res)

            self.parser.update_stats(
                self._stats,
                res,
                getattr(request.config, "context_length", 0),
            )

            return CompletionResponse(text=text, tool_calls=tool_calls, raw=res)

        except Exception as e:
            self.logger.error(f"🚨 [OllamaLLM] Error in complete: {e}")
            return CompletionResponse(text="", tool_calls=[], raw={"error": str(e)})

    # ---------------------------------------------------------
    # STREAMING
    # ---------------------------------------------------------

    async def stream_completion(
        self,
        request: CompletionRequest,
    ) -> AsyncIterator[str]:

        payload = self.payloads.build_chat_payload(request, stream=True)

        loop = asyncio.get_running_loop()
        queue: asyncio.Queue[tuple[str, Any]] = asyncio.Queue()

        def _producer() -> None:
            last_chunk = None
            try:
                for chunk in self.client.chat(**payload):
                    if not isinstance(chunk, dict):
                        continue
                    last_chunk = chunk

                    message = chunk.get("message")
                    if not isinstance(message, dict):
                        continue
                    content = message.get("content")
                    if not isinstance(content, str):
                        continue

                    content = clean_text(content)
                    if not content:
                        continue

                    loop.call_soon_threadsafe(queue.put_nowait, ("token", content))

            except Exception as exc:
                loop.call_soon_threadsafe(queue.put_nowait, ("error", exc))
            finally:
                loop.call_soon_threadsafe(queue.put_nowait, ("done", last_chunk))

        producer_task = loop.run_in_executor(None, _producer)
        final_chunk = None

        try:
            while True:
                event_type, value = await queue.get()

                if event_type == "token":
                    yield value
                    continue
                if event_type == "error":
                    raise value
                if event_type == "done":
                    final_chunk = value
                    break
        finally:
            await producer_task

        if isinstance(final_chunk, dict):
            self.parser.update_stats(
                self._stats,
                final_chunk,
                getattr(request.config, "context_length", 0),
            )

    # ---------------------------------------------------------
    # EMBEDDINGS
    # ---------------------------------------------------------

    async def embed(
        self,
        request: EmbeddingsRequest,
    ) -> EmbeddingsResponse:

        vectors = []

        for text in request.texts:
            payload = self.payloads.build_embedding_payload(request, text)
            res = await self.calls.run_embedding(self.client, payload)

            if not isinstance(res, dict):
                raise RuntimeError("Invalid Ollama embedding response.")

            embedding = res.get("embedding")
            if not isinstance(embedding, list):
                raise RuntimeError(
                    "Ollama embedding response "
                    "does not contain a valid 'embedding' list."
                )

            vectors.append(embedding)

        return EmbeddingsResponse(embeddings=vectors, raw=None)
