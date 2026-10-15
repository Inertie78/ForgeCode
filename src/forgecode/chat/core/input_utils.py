# chat/core/input_utils.py

from __future__ import annotations

import asyncio


async def smart_input(prompt: str = "> ") -> str:
    """
    Lit une entrée utilisateur de manière asynchrone.

    Une ligne terminée par '\\' permet de continuer sur la ligne suivante.

    EOFError est volontairement propagé au caller afin que la boucle
    interactive puisse traiter la fermeture de stdin comme une sortie
    normale.
    """

    lines: list[str] = []
    current_prompt = prompt

    while True:
        line = await asyncio.to_thread(
            input,
            current_prompt,
        )

        clean = line.strip()

        if clean.startswith("/"):
            return clean

        if line.endswith("\\"):
            lines.append(
                line[:-1]
            )
            current_prompt = "… "
            continue

        lines.append(line)
        break

    return "\n".join(lines)
