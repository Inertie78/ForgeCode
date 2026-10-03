# tools/shell/process_manager.py

from __future__ import annotations

import asyncio
from typing import Any, Dict, List, Optional

from forgecode.tools.base_tool import Tool, ToolResult


class ProcessManager:
    """
    Gestionnaire de processus pour les commandes shell.
    """

    def __init__(self):
        self._processes: Dict[str, asyncio.subprocess.Process] = {}
        self._timeouts: Dict[str, float] = {}

    def register(self, pid: int, proc: asyncio.subprocess.Process) -> str:
        """Enregistre un processus."""
        key = f"proc_{pid}"
        self._processes[key] = proc
        return key

    def set_timeout(self, key: str, timeout: float) -> None:
        """Définit un timeout pour un processus."""
        self._timeouts[key] = timeout

    def get(self, key: str) -> Optional[asyncio.subprocess.Process]:
        """Récupère un processus."""
        return self._processes.get(key)

    def remove(self, key: str) -> None:
        """Supprime un processus."""
        if key in self._processes:
            del self._processes[key]
        if key in self._timeouts:
            del self._timeouts[key]

    def list(self) -> List[Dict[str, Any]]:
        """Liste les processus actifs."""
        result = []
        for key, proc in self._processes.items():
            result.append({
                "key": key,
                "pid": proc.pid,
                "returncode": proc.returncode,
                "timeout": self._timeouts.get(key),
            })
        return result

    async def kill(self, key: str) -> bool:
        """Tue un processus."""
        proc = self._processes.get(key)
        if proc:
            try:
                proc.terminate()
                await asyncio.sleep(0.5)
                if proc.returncode is None:
                    proc.kill()
                self.remove(key)
                return True
            except Exception:
                return False
        return False


class ProcessManagerTool(Tool):
    """
    Tool pour gérer les processus shell.
    """

    name = "process_manager"
    description = "Manage shell processes (list, kill, timeout)."

    _manager: Optional[ProcessManager] = None

    @classmethod
    def get_manager(cls) -> ProcessManager:
        """Récupère le gestionnaire de processus."""
        if cls._manager is None:
            cls._manager = ProcessManager()
        return cls._manager

    async def run(self, **kwargs: Any) -> ToolResult:
        """
        Gère les processus.

        Args:
            action: Action à effectuer (list, kill, timeout)
            key: Clé du processus (pour kill, timeout)
            timeout: Valeur du timeout (pour timeout)
        """
        action = kwargs.get("action", "list")
        manager = self.get_manager()

        if action == "list":
            return ToolResult(
                success=True,
                output=manager.list(),
                metadata={"action": "list", "count": len(manager._processes)},
            )

        if action == "kill":
            key = kwargs.get("key")
            if not key:
                return ToolResult(
                    success=False,
                    output=None,
                    error="Key required for kill action",
                )
            success = await manager.kill(key)
            return ToolResult(
                success=success,
                output={"killed": key} if success else None,
                error=None if success else f"Failed to kill process {key}",
            )

        if action == "timeout":
            key = kwargs.get("key")
            timeout = kwargs.get("timeout", 30)
            if not key:
                return ToolResult(
                    success=False,
                    output=None,
                    error="Key required for timeout action",
                )
            manager.set_timeout(key, timeout)
            return ToolResult(
                success=True,
                output={"key": key, "timeout": timeout},
                metadata={"action": "timeout"},
            )

        return ToolResult(
            success=False,
            output=None,
            error=f"Unknown action: {action}",
        )
