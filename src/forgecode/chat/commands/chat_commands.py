# chat/commands/chat_commands.py

class ChatCommands:
    def __init__(self, ctx):
        self.ctx = ctx

    async def up(self):
        self.ctx.renderer.chat_scroll += 1
        return True

    async def down(self):
        self.ctx.renderer.chat_scroll = max(0, self.ctx.renderer.chat_scroll - 1)
        return True

    async def pageup(self):
        self.ctx.renderer.chat_scroll += 20
        return True

    async def pagedown(self):
        self.ctx.renderer.chat_scroll = max(0, self.ctx.renderer.chat_scroll - 20)
        return True

    async def bottom(self):
        self.ctx.renderer.chat_scroll = 0
        return True
