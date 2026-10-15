# chat/runtime/streaming.py

from __future__ import annotations
from typing import AsyncIterator


class StreamRenderer:
    """
    Streaming renderer :
    - ne fait aucun print direct
    - pousse les tokens dans ChatRenderer
    """

    def __init__(self, chat_renderer) -> None:
        self.chat_renderer = chat_renderer

    async def render_stream(self, token_stream: AsyncIterator[str]) -> str:
        buffer = ""

        self.chat_renderer.start_stream_message()

        async for token in token_stream:
            buffer += token
            self.chat_renderer.update_stream_message(buffer)

        self.chat_renderer.end_stream_message(buffer)
        return buffer
