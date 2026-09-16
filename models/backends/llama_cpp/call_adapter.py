# models/llama_cpp/call_adapter.py

import asyncio


class LlamaCppCaller:
    """
    Exécute les appels llama.cpp dans un thread.
    """

    async def run(self, fn, *args):
        """
        Exécute une fonction synchrone dans un thread.
        """
        return await asyncio.to_thread(fn, *args)

    async def run_stream(self, fn):
        """
        Exécute un générateur synchrone dans un thread
        et renvoie un flux asynchrone (vrai streaming).
        """
        loop = asyncio.get_running_loop()
        queue: asyncio.Queue = asyncio.Queue()

        def _producer():
            try:
                for chunk in fn():
                    loop.call_soon_threadsafe(queue.put_nowait, chunk)
            except Exception as e:
                loop.call_soon_threadsafe(queue.put_nowait, e)
            finally:
                loop.call_soon_threadsafe(queue.put_nowait, None)

        # Lancer le producteur dans un thread
        loop.run_in_executor(None, _producer)

        # Consommer en streaming
        while True:
            item = await queue.get()

            if item is None:
                break

            if isinstance(item, Exception):
                raise item

            yield item
