# tools/web/search_web.py

from __future__ import annotations

import aiohttp
from typing import Any

from forgecode.tools.base_tool import Tool, ToolResult


class SearchWebTool(Tool):
    """
    Tool pour effectuer des recherches web.
    """

    name = "search_web"
    description = "Search the web for information (requires internet)."

    # Services de recherche (optionnels)
    SEARCH_URLS = {
        "duckduckgo": "https://html.duckduckgo.com/html/?q={query}",
        "google": "https://www.google.com/search?q={query}",
    }

    USER_AGENT = "Mozilla/5.0 (compatible; ForgeCode/1.0)"

    async def run(self, **kwargs: Any) -> ToolResult:
        """
        Effectue une recherche web.

        Args:
            query: Requête de recherche
            engine: Moteur de recherche (duckduckgo, google)
            max_results: Nombre max de résultats (défaut: 5)
            timeout: Timeout en secondes (défaut: 10)
        """
        query = kwargs.get("query")
        if not query:
            return ToolResult(
                success=False,
                output=None,
                error="Query is required",
            )

        engine = kwargs.get("engine", "duckduckgo")
        max_results = kwargs.get("max_results", 5)
        timeout = kwargs.get("timeout", 10)

        try:
            results = await self._search(query, engine, max_results, timeout)

            return ToolResult(
                success=True,
                output=results,
                metadata={"query": query, "engine": engine, "count": len(results)},
            )

        except Exception as e:
            return ToolResult(
                success=False,
                output=None,
                error=f"Search failed: {e}",
            )

    async def _search(
        self,
        query: str,
        engine: str,
        max_results: int,
        timeout: int,
    ) -> list[dict[str, str]]:
        """Effectue la recherche."""

        url = self.SEARCH_URLS.get(engine)
        if not url:
            raise ValueError(f"Unknown engine: {engine}")

        url = url.format(query=query.replace(" ", "+"))

        headers = {"User-Agent": self.USER_AGENT}

        results = []

        try:
            # --- CORRECTION : Créer un objet ClientTimeout ---
            timeout_obj = aiohttp.ClientTimeout(total=timeout)

            async with aiohttp.ClientSession() as session:
                async with session.get(url, headers=headers, timeout=timeout_obj) as response:
                    if response.status != 200:
                        raise RuntimeError(f"HTTP {response.status}")

                    html = await response.text()

                    # Parser simple (sans BeautifulSoup pour éviter dépendance)
                    import re

                    # Chercher les liens
                    link_pattern = r'<a[^>]+href="([^"]+)"[^>]*>([^<]+)</a>'
                    matches = re.findall(link_pattern, html)

                    for href, text in matches:
                        excluded = ("google", "duckduckgo")
                        if href.startswith("http") and not any(x in href for x in excluded):
                            results.append({
                                "title": text.strip(),
                                "url": href,
                            })
                            if len(results) >= max_results:
                                break

        except aiohttp.ClientError as e:
            raise RuntimeError(f"Network error: {e}") from e

        return results
