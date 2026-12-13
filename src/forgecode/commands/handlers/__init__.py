# commands/handlers/__init__.py

"""Handlers purs des commandes ForgeCode.

Chaque handler est une fonction ``(ctx: CommandContext, args: str)``
sans dépendance à un framework de rendu. Il délègue l'affichage à
``ctx.render`` et ne fait jamais d'I/O directe sur stdout.

Les handlers sont testables en isolation avec ``CliContext`` (print
capturé) ou un ``FakeContext`` (cf. ``tests/commands/_fakes.py``).
"""
