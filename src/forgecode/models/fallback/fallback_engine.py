# models/fallback/fallback_engine.py

from forgecode.core.logger import LoggerManager
logger = LoggerManager.get_logger(__name__)


class FallbackEngine:
    """
    Gère le fallback intelligent en cascade.
    """

    async def safe_complete(self, registry, loader, name, request):
        tried = set()
        current = name

        while True:
            entry = registry.get_entry(current)
            model = loader.load(entry, current)

            try:
                return await model.complete(request)

            except Exception as e:
                tried.add(current)
                fallback = registry.get_fallback(current)

                # Log clair
                logger.warning(
                    f"⚠️ [FALLBACK] Model '{current}' failed ({e}). "
                    f"⚠️ Fallback → '{fallback}'."
                )

                # Aucun fallback configuré
                if not fallback:
                    logger.error(
                        f"🚨 [FALLBACK] No fallback available for '{current}'. "
                        f"Tried: {list(tried)}"
                    )
                    raise

                # Fallback inexistant dans le registry
                if fallback not in registry.list():
                    logger.error(
                        f"🚨 [FALLBACK] Fallback '{fallback}' does not exist. "
                        f"🚨 Tried: {list(tried)}"
                    )
                    raise

                # Boucle détectée
                if fallback in tried:
                    logger.error(
                        f"🚨 [FALLBACK] Circular fallback detected. "
                        f"🚨 Tried: {list(tried)}"
                    )
                    raise

                # Passer au modèle suivant
                current = fallback
