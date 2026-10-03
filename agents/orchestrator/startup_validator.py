# agents/orchestrator/startup_validator.py

import forgecode.core.startup
from forgecode.core.logger import LoggerManager

logger = LoggerManager.get_logger(__name__)


class StartupValidator:
    """
    Encapsule la validation de démarrage.
    """

    def validate(self):
        logger.info("🔍 Validating startup prompts")
        forgecode.core.startup.validate_prompts_or_exit()
        logger.debug("🔧 Startup validation completed")
