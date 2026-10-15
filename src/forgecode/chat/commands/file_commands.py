# chat/commands/file_commands.py

from pathlib import Path

class FileCommands:
    def __init__(self, ctx):
        self.ctx = ctx

    async def loadfile(self, path: str):
        if not path:
            self.ctx.console.error("Usage: /loadfile <path>")
            return

        p = Path(path)
        if not p.exists():
            self.ctx.console.error(f"File not found: {p}")
            return

        content = p.read_text(encoding="utf-8")
        ui = self.ctx.renderer.ui_state

        if ui:
            ui.context.loaded_files.append(str(p))
            ui.context.tokens_used += len(content.split())

        self.ctx.console.success(f"Loaded file: {p}")

    async def files(self):
        ui = self.ctx.renderer.ui_state
        if not ui:
            self.ctx.console.info("No UI context.")
            return

        self.ctx.console.info("Loaded files:")
        for f in ui.context.loaded_files:
            self.ctx.console.print(f" - {f}")
