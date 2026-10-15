# chat/commands/logs_commands.py

class LogsCommands:
    def __init__(self, ctx):
        self.ctx = ctx

    async def up(self):
        ui = self.ctx.renderer.ui_state
        if ui:
            ui.logs.scroll += 1   # remonter dans l’historique
        return True

    async def down(self):
        ui = self.ctx.renderer.ui_state
        if ui:
            ui.logs.scroll = max(0, ui.logs.scroll - 1)  # redescendre vers le bas
        return True

    async def pageup(self):
        ui = self.ctx.renderer.ui_state
        if ui:
            ui.logs.scroll += 10
        return True

    async def pagedown(self):
        ui = self.ctx.renderer.ui_state
        if ui:
            ui.logs.scroll = max(0, ui.logs.scroll - 10)
        return True
