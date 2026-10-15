# tests/core/test_context_builder.py

from forgecode.core.context.context_builder import ContextBuilder, ContextFile


class DummyReader:
    def read(self, path):
        return "hello world"


def test_context_builder():
    b = ContextBuilder(max_tokens=10)
    scored = [("a.py", 3.0)]
    ctx = b.build(scored, DummyReader())

    assert len(ctx) == 1
    assert isinstance(ctx[0], ContextFile)
