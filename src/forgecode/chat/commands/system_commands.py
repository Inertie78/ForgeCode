# chat/commands/system_commands.py

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any


class SystemCommands:
    """
    Commandes système de ForgeCode.

    Cette classe centralise les commandes globales :
        /help
        /auto
        /reset
        /clear
        /exit
        /savechat
        /savelog
        /debug
    """

    def __init__(
        self,
        ctx: Any,
        router: Any | None = None,
    ) -> None:
        self.ctx = ctx
        self.router = router

    # ------------------------------------------------------------------
    # HELP GLOBAL
    # ------------------------------------------------------------------

    async def help(self, arg: str = ""):
        arg = arg.strip()

        if not arg:
            text = (
                "[yellow]=== Commandes générales ===[/yellow]\n"
                "/help              Affiche cette aide\n"
                "/help model        Aide détaillée pour les modèles\n"
                "/reset             Réinitialise la session\n"
                "/clear             Efface l'écran\n"
                "/exit              Quitte ForgeCode\n"
                "/savechat          Sauvegarde le chat\n"
                "/savelog           Sauvegarde le log\n"
                "/auto <prompt>     Lance le mode autonome\n"
                "/debug <on or off> Active ou désactive le mode debug\n\n"

                "[yellow]=== Commandes modèles ===[/yellow]\n"
                "/model list\n"
                "/model current\n"
                "/model use <name>\n"
                "/model auto\n"
                "/model info [name]\n"
                "/model unload <name>\n"
                "/model reload <name>\n"
                "/model search <keyword>\n"
                "/model load <name>\n"
                "/model stats\n"
                "/model profile\n\n"

                "[yellow]=== Commandes fichiers ===[/yellow]\n"
                "/loadfile <path>\n"
                "/files\n\n"

                "[yellow]=== Commandes chat ===[/yellow]\n"
                "/up\n"
                "/down\n"
                "/pageup\n"
                "/pagedown\n"
                "/bottom\n\n"

                "[yellow]=== Commandes logs ===[/yellow]\n"
                "/logup\n"
                "/logdown\n"
                "/logpageup\n"
                "/logpagedown\n"
            )
            self.ctx.console.print(text)
            return

        if arg == "model":
            await self.help_model()
            return

        self.ctx.console.error("Usage: /help [model]")

    async def help_model(self):
        text = (
            "[yellow]=== Aide détaillée : "
            "commandes /model ===[/yellow]\n\n"
            "/model list           Liste tous les modèles chargés\n"
            "/model current        Affiche le modèle actif\n"
            "/model use <name>     Active un modèle\n"
            "/model auto           Sélection automatique\n"
            "/model info [name]    Infos détaillées\n"
            "/model unload <name>  Décharge un modèle\n"
            "/model reload <name>  Recharge un modèle\n"
            "/model search <kw>    Recherche par mot-clé\n"
            "/model load <name>    Charge depuis config/models.json\n"
            "/model stats          Affiche VRAM/RAM + backend\n"
            "/model profile        Mesure la VRAM utilisée\n"
        )
        self.ctx.console.print(text)

    # ------------------------------------------------------------------
    # /auto — helpers
    # ------------------------------------------------------------------

    def _auto_error(
        self,
        message: str,
        *,
        command: str | None = None,
        model: str | None = None,
        workspace_root: str | None = None,
        exception: BaseException | None = None,
    ) -> dict:
        """Build a standardized error dict for /auto."""
        metadata: dict = {}
        if command:
            metadata["command"] = command
        if model:
            metadata["model"] = model
        if workspace_root:
            metadata["workspace_root"] = workspace_root
        if exception is not None:
            metadata["exception_type"] = type(exception).__name__
        return {
            "success": False,
            "output": "",
            "error": message,
            "metadata": metadata,
        }

    def _validate_auto_prompt(self, prompt: str) -> dict | None:
        if not prompt.strip():
            self.ctx.console.error("Usage: /auto <prompt>")
            return self._auto_error("Empty autonomous prompt", command="/auto")
        return None

    def _get_auto_renderer(self) -> tuple[Any, dict | None]:
        renderer = getattr(self.ctx, "renderer", None)
        if renderer is None:
            self.ctx.console.error("Renderer is not initialized.")
            return None, self._auto_error("Renderer is not initialized")
        return renderer, None

    def _update_auto_status(self, renderer: Any) -> Any:
        """Update ui_state.status if present."""
        ui = getattr(renderer, "ui_state", None)
        status = getattr(ui, "status", None)
        if status is None:
            return ui
        if hasattr(status, "agent"):
            status.agent = "Orchestrator"
        if hasattr(status, "mode"):
            status.mode = "auto"
        if hasattr(status, "step"):
            try:
                status.step += 1
            except (TypeError, AttributeError):
                status.step = 1
        return ui

    def _get_auto_model_manager(self) -> tuple[Any, dict | None]:
        model_manager = getattr(self.ctx, "model_manager", None)
        if model_manager is None:
            error = "No model manager is configured."
            self.ctx.console.error(error)
            return None, self._auto_error(error)
        return model_manager, None

    def _get_auto_model(
        self, model_manager: Any
    ) -> tuple[Any, str, dict | None]:
        try:
            model_name = model_manager.get_current()
        except Exception as exc:
            error = f"Unable to determine current model: {exc}"
            self.ctx.console.error(error)
            return None, "", self._auto_error(error, exception=exc)

        if not model_name:
            error = "No active model is configured."
            self.ctx.console.error(error)
            return None, "", self._auto_error(error)

        try:
            model = model_manager.get(model_name)
        except Exception as exc:
            error = f"Unable to load model {model_name!r}: {exc}"
            self.ctx.console.error(error)
            return None, "", self._auto_error(
                error, model=model_name, exception=exc,
            )

        if model is None:
            error = f"Model manager returned None for model {model_name!r}."
            self.ctx.console.error(error)
            return None, "", self._auto_error(error, model=model_name)

        return model, model_name, None

    def _build_auto_orchestrator(
        self,
        model: Any,
        model_manager: Any,
        workspace_root: str,
    ) -> tuple[Any, dict | None]:
        """Build AgentOrchestrator (with fallback for old signature)."""
        try:
            from forgecode.agents.orchestrator.base import AgentOrchestrator
        except ImportError as exc:
            error = f"Unable to import AgentOrchestrator: {exc}"
            self.ctx.console.error(error)
            return None, self._auto_error(error, exception=exc)

        try:
            orchestrator = AgentOrchestrator(
                llm=model,
                tools=None,
                memory=None,
                workspace_root=str(workspace_root),
                min_score=80,
                model_manager=model_manager,
            )
        except TypeError:
            try:
                orchestrator = AgentOrchestrator(
                    llm=model,
                    tools=None,
                    memory=None,
                    workspace_root=str(workspace_root),
                    min_score=80,
                )
            except Exception as fallback_exc:
                error = f"Unable to initialize orchestrator: {fallback_exc}"
                self.ctx.console.error(error)
                return None, self._auto_error(error, exception=fallback_exc)
        except Exception as exc:
            error = f"Unable to initialize orchestrator: {exc}"
            self.ctx.console.error(error)
            return None, self._auto_error(error, exception=exc)

        return orchestrator, None

    def _prepare_auto_messages(self, renderer: Any) -> list:
        messages = getattr(renderer, "messages", None)
        if messages is None:
            messages = []
            setattr(renderer, "messages", messages)
        return messages

    @staticmethod
    def _normalize_auto_result(result: Any) -> str:
        if result is None:
            return "Orchestrator completed without returning a result."
        if isinstance(result, str):
            return result
        return str(result)

    def _post_run_ui_update(
        self,
        renderer: Any,
        messages: list,
        normalized_result: str,
        ui: Any,
    ) -> None:
        if not messages or messages[-1] != ("assistant", normalized_result):
            messages.append(("assistant", normalized_result))

        if hasattr(renderer, "chat_scroll"):
            renderer.chat_scroll = 0

        render_layout = getattr(renderer, "render_layout", None)
        if callable(render_layout) and ui is not None:
            try:
                render_layout(ui)
            except Exception:
                pass

    # ------------------------------------------------------------------
    # /auto
    # ------------------------------------------------------------------

    async def auto(self, prompt: str):
        """
        Lance l'orchestrateur avec le prompt fourni.

        Utilise AgentOrchestrator.handle() qui passe par le
        PlannerAgent (avec son fallback déterministe pour les
        commandes simples comme Append).
        """
        prompt = prompt.strip()

        if (err := self._validate_auto_prompt(prompt)) is not None:
            return err

        renderer, err = self._get_auto_renderer()
        if err is not None:
            return err

        ui = self._update_auto_status(renderer)

        model_manager, err = self._get_auto_model_manager()
        if err is not None:
            return err

        model, model_name, err = self._get_auto_model(model_manager)
        if err is not None:
            return err

        workspace_root = getattr(self.ctx, "workspace_root", "workspace")
        if not workspace_root:
            workspace_root = "workspace"

        orchestrator, err = self._build_auto_orchestrator(
            model, model_manager, workspace_root,
        )
        if err is not None:
            return err

        self.ctx.orchestrator = orchestrator

        # Execute via the orchestrator (uses PlannerAgent internally)
        try:
            result = await orchestrator.handle(prompt)
        except Exception as exc:
            error = f"Orchestrator execution failed: {exc}"
            self.ctx.console.error(error)
            return self._auto_error(error, model=model_name, exception=exc)

        normalized_result = self._normalize_auto_result(result)
        messages = self._prepare_auto_messages(renderer)
        self._post_run_ui_update(renderer, messages, normalized_result, ui)

        return {
            "success": True,
            "output": normalized_result,
            "error": None,
            "metadata": {
                "model": model_name,
                "workspace_root": str(workspace_root),
                "mode": "auto",
            },
        }

    # ------------------------------------------------------------------
    # RESET, CLEAR, EXIT, SAVECHAT, SAVELOG, DEBUG
    # ------------------------------------------------------------------

    async def reset(self):
        self.ctx.console.info("Session réinitialisée.")
        renderer = self.ctx.renderer
        messages = getattr(renderer, "messages", None)
        if messages is not None:
            messages.clear()
        if hasattr(renderer, "chat_scroll"):
            renderer.chat_scroll = 0
        ui = getattr(renderer, "ui_state", None)
        if ui is not None:
            logs = getattr(ui, "logs", None)
            if logs is not None:
                log_messages = getattr(logs, "logs", None)
                if log_messages is not None:
                    log_messages.clear()
                if hasattr(logs, "scroll"):
                    logs.scroll = 0

    async def clear(self):
        renderer = self.ctx.renderer
        messages = getattr(renderer, "messages", None)
        if messages is not None:
            messages.clear()
        if hasattr(renderer, "chat_scroll"):
            renderer.chat_scroll = 0
        ui = getattr(renderer, "ui_state", None)
        if ui is not None:
            logs = getattr(ui, "logs", None)
            if logs is not None:
                log_messages = getattr(logs, "logs", None)
                if log_messages is not None:
                    log_messages.clear()
                if hasattr(logs, "scroll"):
                    logs.scroll = 0

    async def exit(self):
        self.ctx.console.info("Exiting ForgeCode...")
        raise KeyboardInterrupt

    async def savechat(self):
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        path = Path(f"chat_{timestamp}.txt")
        messages = getattr(self.ctx.renderer, "messages", [])
        with path.open("w", encoding="utf-8") as file:
            for role, message in messages:
                file.write(f"{role.upper()}:\n{message}\n\n")
        self.ctx.console.success(f"Chat saved to {path}")

    async def savelog(self):
        timestamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        path = Path(f"logs_{timestamp}.txt")
        ui = getattr(self.ctx.renderer, "ui_state", None)
        logs = []
        if ui is not None:
            logs_state = getattr(ui, "logs", None)
            if logs_state is not None:
                logs = getattr(logs_state, "logs", [])
        with path.open("w", encoding="utf-8") as file:
            for line in logs:
                file.write(str(line) + "\n")
        self.ctx.console.success(f"Logs saved to {path}")

    async def debug(self, arg: str = ""):
        from forgecode.core.config import get_settings
        settings = get_settings()
        arg = arg.strip().lower()
        if arg in ("on", "true", "1"):
            settings.debug = True
            self.ctx.console.success("Debug mode enabled")
            return
        if arg in ("off", "false", "0"):
            settings.debug = False
            self.ctx.console.success("Debug mode disabled")
            return
        self.ctx.console.info(f"Debug mode is currently: {settings.debug}")
