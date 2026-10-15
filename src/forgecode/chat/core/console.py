# chat/core/console.py

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass
class ForgeConsole:
    """
    Console unifiée de ForgeCode.

    Tous les messages sont envoyés vers le renderer associé
    au CLIContext.

    Cette implémentation est volontairement tolérante afin de
    fonctionner aussi bien avec le renderer complet de l'interface
    qu'avec les renderers minimaux utilisés par les tests.
    """

    ctx: Any

    @classmethod
    def create(cls, ctx: Any) -> "ForgeConsole":
        return cls(ctx=ctx)

    # ------------------------------------------------------------------
    # INTERNAL
    # ------------------------------------------------------------------

    def _get_renderer(self) -> Any:
        """
        Retourne le renderer du contexte.

        Une erreur explicite est levée si le contexte est mal initialisé.
        """

        if self.ctx is None:
            raise RuntimeError(
                "ForgeConsole: context is not initialized"
            )

        renderer = getattr(
            self.ctx,
            "renderer",
            None,
        )

        if renderer is None:
            raise RuntimeError(
                "ForgeConsole: renderer is not initialized"
            )

        return renderer

    def _get_messages(self) -> list:
        """
        Retourne la collection de messages du renderer.

        Si elle n'existe pas encore, elle est créée.
        """

        renderer = self._get_renderer()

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

        return messages

    # ------------------------------------------------------------------
    # BASE OUTPUT
    # ------------------------------------------------------------------

    def print(
        self,
        message: str,
    ) -> None:
        """
        Ajoute un message assistant au renderer.
        """

        renderer = self._get_renderer()
        messages = self._get_messages()

        messages.append(
            (
                "assistant",
                str(message),
            )
        )

        # Certains renderers de test ne possèdent pas cet attribut.
        if hasattr(renderer, "chat_scroll"):
            renderer.chat_scroll = 0

    # ------------------------------------------------------------------
    # STATUS
    # ------------------------------------------------------------------

    def status(
        self,
        message: str,
        *args: Any,
        **kwargs: Any,
    ) -> None:
        """
        Affiche un message de statut.

        Compatible avec les anciens appels :

            console.status("...")

        Les arguments supplémentaires sont volontairement acceptés
        afin d'éviter qu'un appel historique à l'ancienne API casse
        l'exécution.
        """

        self.print(
            f"[blue]⏳ {message}[/blue]"
        )

    # ------------------------------------------------------------------
    # INFO
    # ------------------------------------------------------------------

    def info(
        self,
        message: str,
    ) -> None:
        self.print(
            f"[cyan]ℹ {message}[/cyan]"
        )

    # ------------------------------------------------------------------
    # SUCCESS
    # ------------------------------------------------------------------

    def success(
        self,
        message: str,
    ) -> None:
        self.print(
            f"[green]✔ {message}[/green]"
        )

    # ------------------------------------------------------------------
    # WARNING
    # ------------------------------------------------------------------

    def warning(
        self,
        message: str,
    ) -> None:
        self.print(
            f"[yellow]⚠ {message}[/yellow]"
        )

    # ------------------------------------------------------------------
    # ERROR
    # ------------------------------------------------------------------

    def error(
        self,
        message: str,
    ) -> None:
        self.print(
            f"[bold red]✖ {message}[/bold red]"
        )

    # ------------------------------------------------------------------
    # SYSTEM
    # ------------------------------------------------------------------

    def system(
        self,
        message: str,
    ) -> None:
        self.print(
            f"[magenta]{message}[/magenta]"
        )

    # ------------------------------------------------------------------
    # USER MESSAGE
    # ------------------------------------------------------------------

    def user_message(
        self,
        message: str,
    ) -> None:
        self.print(
            f"[bold white][You][/bold white]\n"
            f"{message}"
        )

    # ------------------------------------------------------------------
    # ASSISTANT MESSAGE
    # ------------------------------------------------------------------

    def assistant_message(
        self,
        message: str,
    ) -> None:
        self.print(
            f"[bold cyan][ForgeCode][/bold cyan]\n"
            f"{message}"
        )

    # ------------------------------------------------------------------
    # MARKDOWN
    # ------------------------------------------------------------------

    def markdown(
        self,
        text: str,
    ) -> None:
        """
        Envoie du markdown sans dépendance à Rich.
        """

        self.print(text)

    # ------------------------------------------------------------------
    # PANEL
    # ------------------------------------------------------------------

    def panel(
        self,
        title: str,
        content: str,
        style: str = "cyan",
    ) -> None:
        self.print(
            f"[{style}][{title}][/{style}]\n"
            f"{content}"
        )

    # ------------------------------------------------------------------
    # TABLE
    # ------------------------------------------------------------------

    def table(
        self,
        title: str,
        columns: list[str],
        rows: list[list[str]],
    ) -> None:
        lines = [
            f"[bold]{title}[/bold]",
            " | ".join(columns),
            "-" * 40,
        ]

        for row in rows:
            lines.append(
                " | ".join(
                    str(value)
                    for value in row
                )
            )

        self.print(
            "\n".join(lines)
        )

    # ------------------------------------------------------------------
    # RULE
    # ------------------------------------------------------------------

    def rule(
        self,
        title: str = "",
    ) -> None:
        if title:
            self.print(
                f"────────── {title} ──────────"
            )
        else:
            self.print(
                "──────────────────────────────"
            )

    # ------------------------------------------------------------------
    # PROMPT
    # ------------------------------------------------------------------

    def prompt(
        self,
        prompt_text: str = "> ",
    ) -> str:
        """
        Les prompts interactifs ne sont pas supportés dans le renderer
        chat unifié.
        """

        raise RuntimeError(
            "prompt() ne doit pas être utilisé "
            "dans le chat UI unifié."
        )
