# tools/web/scrape_url.py

from __future__ import annotations

import aiohttp
from typing import Any

from forgecode.tools.base_tool import Tool, ToolResult


class ScrapeUrlTool(Tool):
    """
    Tool pour scraper le contenu d'une URL.
    """

    name = "scrape_url"
    description = "Scrape content from a URL (requires internet)."

    USER_AGENT = "Mozilla/5.0 (compatible; ForgeCode/1.0)"

    async def run(self, **kwargs: Any) -> ToolResult:
        """
        Scrape le contenu d'une URL.

        Args:
            url: URL à scraper
            max_chars: Nombre max de caractères (défaut: 10000)
            timeout: Timeout en secondes (défaut: 15)
        """
        url = kwargs.get("url")
        if not url:
            return ToolResult(
                success=False,
                output=None,
                error="URL is required",
            )

        max_chars = kwargs.get("max_chars", 10000)
        timeout = kwargs.get("timeout", 15)

        try:
            content = await self._scrape(url, max_chars, timeout)

            return ToolResult(
                success=True,
                output=content,
                metadata={"url": url, "chars": len(content)},
            )

        except Exception as e:
            return ToolResult(
                success=False,
                output=None,
                error=f"Scraping failed: {e}",
            )

    async def _scrape(self, url: str, max_chars: int, timeout: int) -> str:
        """Scrape le contenu d'une URL."""

        headers = {"User-Agent": self.USER_AGENT}

        try:
            # --- CORRECTION : Créer un objet ClientTimeout ---
            timeout_obj = aiohttp.ClientTimeout(total=timeout)

            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, timeout=timeout_obj) as response:
                    if response.status != 200:
                        raise RuntimeError(f"HTTP {response.status}")

                    content = await response.text()

                    # Extraire le texte principal (simple)
                    import re

                    # Enlever les balises script et style
                    content = re.sub(r'<script[^>]*>.*?</script>', '', content, flags=re.DOTALL)
                    content = re.sub(r'<style[^>]*>.*?</style>', '', content, flags=re.DOTALL)

                    # Enlever les balises HTML
                    content = re.sub(r'<[^>]+>', ' ', content)

                    # Nettoyer les espaces
                    content = re.sub(r'\s+', ' ', content).strip()

                    return content[:max_chars]

        except aiohttp.ClientError as e:
            raise RuntimeError(f'Network error: {e}') from e
