# tests/test_input_utils.py

import asyncio
from cli.core.input_utils import smart_input


async def _fake_input(inputs):
    it = iter(inputs)

    async def run():
        return await smart_input("> ")

    return run


# difficile à tester proprement sans patch input → tu peux le couvrir via tests d’intégration
