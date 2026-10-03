# cli/commands/system_commands.py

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

    async def help(
        self,
        arg: str = "",
    ):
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
            return await self.help_model()

        self.ctx.console.error(
            "Usage: /help [model]"
        )

    # ------------------------------------------------------------------
    # HELP MODEL
    # ------------------------------------------------------------------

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
    # /auto
    # ------------------------------------------------------------------

    async def auto(  # pylint: disable=too-many-branches,too-many-statements
        self,
        prompt: str,
    ):
        """
        Lance l'agent autonome avec le prompt fourni.

        Important :
        - fonctionne avec le renderer complet ;
        - fonctionne avec les renderers minimaux des tests ;
        - ne suppose pas que ui_state existe ;
        - ne suppose pas que ui_state.status existe ;
        - ne suppose pas que render_layout() existe ;
        - retourne toujours le résultat de l'agent.
        """

        prompt = prompt.strip()

        if not prompt:
            self.ctx.console.error(
                "Usage: /auto <prompt>"
            )
            return {
                "success": False,
                "output": "",
                "error": "Empty autonomous prompt",
                "metadata": {
                    "command": "/auto",
                },
            }

        renderer = getattr(
            self.ctx,
            "renderer",
            None,
        )

        if renderer is None:
            self.ctx.console.error(
                "Renderer is not initialized."
            )

            return {
                "success": False,
                "output": "",
                "error": "Renderer is not initialized",
                "metadata": {},
            }

        # --------------------------------------------------------------
        # UI STATE
        # --------------------------------------------------------------
        #
        # Le renderer de test peut avoir :
        #
        #     ui_state = None
        #
        # Il ne faut donc surtout pas faire directement :
        #
        #     renderer.ui_state.status
        #
        # On met à jour l'état uniquement s'il existe réellement.
        #

        ui = getattr(
            renderer,
            "ui_state",
            None,
        )

        status = getattr(
            ui,
            "status",
            None,
        )

        if status is not None:
            if hasattr(status, "agent"):
                status.agent = "AutonomousAgent"

            if hasattr(status, "mode"):
                status.mode = "auto"

            if hasattr(status, "step"):
                try:
                    status.step += 1
                except (TypeError, AttributeError):
                    status.step = 1

        # --------------------------------------------------------------
        # IMPORTS
        # --------------------------------------------------------------

        try:
            from forgecode.agents.autonomous.autonomous_agent import (
                AutonomousAgent,
            )

            from forgecode.agents.orchestrator.base import (
                AgentOrchestrator,
            )

        except ImportError as exc:
            error = (
                "Unable to initialize autonomous agent: "
                f"{exc}"
            )

            self.ctx.console.error(error)

            return {
                "success": False,
                "output": "",
                "error": error,
                "metadata": {
                    "exception_type": type(exc).__name__,
                },
            }

        # --------------------------------------------------------------
        # MODEL MANAGER
        # --------------------------------------------------------------

        model_manager = getattr(
            self.ctx,
            "model_manager",
            None,
        )

        if model_manager is None:
            error = (
                "No model manager is configured."
            )

            self.ctx.console.error(error)

            return {
                "success": False,
                "output": "",
                "error": error,
                "metadata": {},
            }

        # --------------------------------------------------------------
        # CURRENT MODEL
        # --------------------------------------------------------------

        try:
            model_name = model_manager.get_current()

        except Exception as exc:
            error = (
                "Unable to determine current model: "
                f"{exc}"
            )

            self.ctx.console.error(error)

            return {
                "success": False,
                "output": "",
                "error": error,
                "metadata": {
                    "exception_type": type(exc).__name__,
                },
            }

        if not model_name:
            error = (
                "No active model is configured."
            )

            self.ctx.console.error(error)

            return {
                "success": False,
                "output": "",
                "error": error,
                "metadata": {},
            }

        # --------------------------------------------------------------
        # MODEL INSTANCE
        # --------------------------------------------------------------

        try:
            model = model_manager.get(
                model_name
            )

        except Exception as exc:
            error = (
                f"Unable to load model "
                f"{model_name!r}: {exc}"
            )

            self.ctx.console.error(error)

            return {
                "success": False,
                "output": "",
                "error": error,
                "metadata": {
                    "model": model_name,
                    "exception_type": type(exc).__name__,
                },
            }

        if model is None:
            error = (
                f"Model manager returned None "
                f"for model {model_name!r}."
            )

            self.ctx.console.error(error)

            return {
                "success": False,
                "output": "",
                "error": error,
                "metadata": {
                    "model": model_name,
                },
            }

        # --------------------------------------------------------------
        # WORKSPACE
        # --------------------------------------------------------------

        workspace_root = getattr(
            self.ctx,
            "workspace_root",
            "workspace",
        )

        if not workspace_root:
            workspace_root = "workspace"

        # --------------------------------------------------------------
        # ORCHESTRATOR
        # --------------------------------------------------------------

        try:
            orchestrator = AgentOrchestrator(
                llm=model,
                tools=None,
                memory=None,
                workspace_root=str(
                    workspace_root
                ),
                min_score=80,
                model_manager=model_manager,
            )

        except TypeError as exc:
            # Compatibilité avec une éventuelle version plus ancienne
            # de l'orchestrateur qui ne possède pas encore
            # model_manager.
            try:
                orchestrator = AgentOrchestrator(
                    llm=model,
                    tools=None,
                    memory=None,
                    workspace_root=str(
                        workspace_root
                    ),
                    min_score=80,
                )

            except Exception:
                error = (
                    "Unable to initialize orchestrator: "
                    f"{exc}"
                )

                self.ctx.console.error(error)

                return {
                    "success": False,
                    "output": "",
                    "error": error,
                    "metadata": {
                        "exception_type": type(exc).__name__,
                    },
                }

        except Exception as exc:
            error = (
                "Unable to initialize orchestrator: "
                f"{exc}"
            )

            self.ctx.console.error(error)

            return {
                "success": False,
                "output": "",
                "error": error,
                "metadata": {
                    "exception_type": type(exc).__name__,
                },
            }

        self.ctx.orchestrator = orchestrator

        # --------------------------------------------------------------
        # AUTONOMOUS AGENT
        # --------------------------------------------------------------

        try:
            autonomous = AutonomousAgent(
                orchestrator,
                max_iters=6,
            )

        except TypeError:
            # Compatibilité éventuelle avec une signature plus simple.
            try:
                autonomous = AutonomousAgent(
                    orchestrator
                )

            except Exception as exc:
                error = (
                    "Unable to initialize autonomous agent: "
                    f"{exc}"
                )

                self.ctx.console.error(error)

                return {
                    "success": False,
                    "output": "",
                    "error": error,
                    "metadata": {
                        "exception_type": type(exc).__name__,
                    },
                }

        except Exception as exc:
            error = (
                "Unable to initialize autonomous agent: "
                f"{exc}"
            )

            self.ctx.console.error(error)

            return {
                "success": False,
                "output": "",
                "error": error,
                "metadata": {
                    "exception_type": type(exc).__name__,
                },
            }

        # --------------------------------------------------------------
        # MESSAGES
        # --------------------------------------------------------------

        messages = getattr(
            renderer,
            "messages",
            None,
        )

        if messages is None:
            messages = []
            setattr(
                renderer,
                "messages",
                messages,
            )

        # --------------------------------------------------------------
        # EXECUTION
        # --------------------------------------------------------------

        try:
            result = await autonomous.run(
                prompt,
                messages,
            )

        except Exception as exc:
            error = (
                "Autonomous agent execution failed: "
                f"{exc}"
            )

            self.ctx.console.error(error)

            return {
                "success": False,
                "output": "",
                "error": error,
                "metadata": {
                    "exception_type": type(exc).__name__,
                    "model": model_name,
                },
            }

        # --------------------------------------------------------------
        # RESULT NORMALIZATION
        # --------------------------------------------------------------

        if result is None:
            normalized_result = (
                "Autonomous agent completed "
                "without returning a result."
            )

        elif isinstance(result, str):
            normalized_result = result

        else:
            normalized_result = str(result)

        # L'agent peut déjà avoir écrit dans renderer.messages.
        # On ajoute ici le résultat final uniquement s'il n'est pas
        # déjà présent comme dernier message.
        if not messages or messages[-1] != (
            "assistant",
            normalized_result,
        ):
            messages.append(
                (
                    "assistant",
                    normalized_result,
                )
            )

        if hasattr(
            renderer,
            "chat_scroll",
        ):
            renderer.chat_scroll = 0

        # --------------------------------------------------------------
        # RENDER LAYOUT
        # --------------------------------------------------------------
        #
        # Le renderer utilisé par les tests peut ne pas avoir
        # render_layout() ou avoir un ui_state incomplet.
        #

        render_layout = getattr(
            renderer,
            "render_layout",
            None,
        )

        if callable(render_layout) and ui is not None:
            try:
                render_layout(ui)
            except Exception:
                # Le rendu UI ne doit jamais transformer une exécution
                # réussie de l'agent en échec de commande.
                pass

        return {
            "success": True,
            "output": normalized_result,
            "error": None,
            "metadata": {
                "model": model_name,
                "workspace_root": str(
                    workspace_root
                ),
                "mode": "auto",
            },
        }

    # ------------------------------------------------------------------
    # RESET
    # ------------------------------------------------------------------

    async def reset(self):
        self.ctx.console.info(
            "Session réinitialisée."
        )

        renderer = self.ctx.renderer

        messages = getattr(
            renderer,
            "messages",
            None,
        )

        if messages is not None:
            messages.clear()

        if hasattr(
            renderer,
            "chat_scroll",
        ):
            renderer.chat_scroll = 0

        ui = getattr(
            renderer,
            "ui_state",
            None,
        )

        if ui is not None:
            logs = getattr(
                ui,
                "logs",
                None,
            )

            if logs is not None:
                log_messages = getattr(
                    logs,
                    "logs",
                    None,
                )

                if log_messages is not None:
                    log_messages.clear()

                if hasattr(
                    logs,
                    "scroll",
                ):
                    logs.scroll = 0

    # ------------------------------------------------------------------
    # CLEAR
    # ------------------------------------------------------------------

    async def clear(self):
        renderer = self.ctx.renderer

        messages = getattr(
            renderer,
            "messages",
            None,
        )

        if messages is not None:
            messages.clear()

        if hasattr(
            renderer,
            "chat_scroll",
        ):
            renderer.chat_scroll = 0

        ui = getattr(
            renderer,
            "ui_state",
            None,
        )

        if ui is not None:
            logs = getattr(
                ui,
                "logs",
                None,
            )

            if logs is not None:
                log_messages = getattr(
                    logs,
                    "logs",
                    None,
                )

                if log_messages is not None:
                    log_messages.clear()

                if hasattr(
                    logs,
                    "scroll",
                ):
                    logs.scroll = 0

    # ------------------------------------------------------------------
    # EXIT
    # ------------------------------------------------------------------

    async def exit(self):
        self.ctx.console.info(
            "Exiting ForgeCode..."
        )

        raise KeyboardInterrupt

    # ------------------------------------------------------------------
    # SAVECHAT
    # ------------------------------------------------------------------

    async def savechat(self):
        timestamp = datetime.now().strftime(
            "%Y-%m-%d_%H-%M-%S"
        )

        path = Path(
            f"chat_{timestamp}.txt"
        )

        messages = getattr(
            self.ctx.renderer,
            "messages",
            [],
        )

        with path.open(
            "w",
            encoding="utf-8",
        ) as file:
            for role, message in messages:
                file.write(
                    f"{role.upper()}:\n"
                    f"{message}\n\n"
                )

        self.ctx.console.success(
            f"Chat saved to {path}"
        )

    # ------------------------------------------------------------------
    # SAVELOG
    # ------------------------------------------------------------------

    async def savelog(self):
        timestamp = datetime.now().strftime(
            "%Y-%m-%d_%H-%M-%S"
        )

        path = Path(
            f"logs_{timestamp}.txt"
        )

        ui = getattr(
            self.ctx.renderer,
            "ui_state",
            None,
        )

        logs = []

        if ui is not None:
            logs_state = getattr(
                ui,
                "logs",
                None,
            )

            if logs_state is not None:
                logs = getattr(
                    logs_state,
                    "logs",
                    [],
                )

        with path.open(
            "w",
            encoding="utf-8",
        ) as file:
            for line in logs:
                file.write(
                    str(line) + "\n"
                )

        self.ctx.console.success(
            f"Logs saved to {path}"
        )

    # ------------------------------------------------------------------
    # DEBUG MODE
    # ------------------------------------------------------------------

    async def debug(
        self,
        arg: str = "",
    ):
        from forgecode.core.config import get_settings

        settings = get_settings()

        arg = arg.strip().lower()

        if arg in (
            "on",
            "true",
            "1",
        ):
            settings.debug = True

            self.ctx.console.success(
                "Debug mode enabled"
            )

            return

        if arg in (
            "off",
            "false",
            "0",
        ):
            settings.debug = False

            self.ctx.console.success(
                "Debug mode disabled"
            )

            return

        self.ctx.console.info(
            f"Debug mode is currently: "
            f"{settings.debug}"
        )
