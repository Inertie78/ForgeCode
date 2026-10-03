# cli/commands/model_commands.py

from __future__ import annotations
from pathlib import Path
import json

from forgecode.models.core.model_loader import BACKENDS
from forgecode.models.selection.scoring.selector import ModelSelector
from forgecode.models.selection.task_router import TaskRouter
from forgecode.models.core.base import LLMConfig


class ModelCommands:
    def __init__(self, ctx):
        self.ctx = ctx
        self.mm = ctx.model_manager
        self.selector = ModelSelector(self.mm)
        self.router = TaskRouter(self.selector)

    # ---------------------------------------------------------
    # BASIC
    # ---------------------------------------------------------

    async def list(self):
        self.ctx.console.info("📦 Modèles disponibles :")
        for name, entry in self.mm._registry.items():
            backend = entry["backend"]
            tier = entry.get("tier", "core")
            role = entry.get("role", "general")
            loaded = "loaded" if entry["instance"] else "lazy"
            self.ctx.console.print(f" - {name} [{backend}] ({tier}, {role}, {loaded})")

    async def current(self):
        cur = self.mm._current
        entry = self.mm._registry[cur]
        backend = entry["backend"]
        self.ctx.console.success(f"Modèle actif : {cur} [{backend}]")

    async def use(self, name: str):
        if name not in self.mm._registry:
            self.ctx.console.error(f"Modèle inconnu : {name}")
            return

        self.mm.set_current(name)
        self.ctx.console.success(f"Modèle actif : {name}")

    async def auto(self):
        best = self.selector.pick_best()
        self.mm.set_current(best)
        self.ctx.console.success(f"Modèle sélectionné automatiquement : {best}")

    # ---------------------------------------------------------
    # INFO
    # ---------------------------------------------------------

    async def info(self, name: str | None = None):
        if name is None:
            name = self.mm._current

        if name not in self.mm._registry:
            self.ctx.console.error(f"Modèle inconnu : {name}")
            return

        entry = self.mm._registry[name]
        cfg = entry["config"]

        self.ctx.console.info(f"ℹ️ Informations détaillées pour : {name}")
        self.ctx.console.print(f"Backend       : {entry['backend']}")
        self.ctx.console.print(f"Tier          : {entry.get('tier')}")
        self.ctx.console.print(f"Role          : {entry.get('role')}")
        self.ctx.console.print(f"Model name    : {cfg.model_name}")
        self.ctx.console.print(f"Température   : {cfg.temperature}")
        self.ctx.console.print(f"Max tokens    : {cfg.max_tokens}")
        self.ctx.console.print(f"Loaded        : {entry['instance'] is not None}")

        extra = cfg.extra or {}
        if extra:
            self.ctx.console.print("Extra :")
            for k, v in extra.items():
                self.ctx.console.print(f"  - {k}: {v}")

    # ---------------------------------------------------------
    # LOAD / UNLOAD / RELOAD
    # ---------------------------------------------------------

    async def unload(self, name: str):
        if name not in self.mm._registry:
            self.ctx.console.error(f"Modèle inconnu : {name}")
            return

        self.mm.unload(name)
        self.ctx.console.success(f"Modèle déchargé : {name}")

        if self.mm._current == name:
            all_models = self.mm.list_models()
            if all_models:
                self.mm.set_current(all_models[0])

    async def reload(self, name: str):
        if name not in self.mm._registry:
            self.ctx.console.error(f"Modèle inconnu : {name}")
            return

        self.mm.unload(name)
        self.mm.get(name)
        self.ctx.console.success(f"Modèle rechargé : {name}")

    async def load(self, name: str):
        config_path = Path("config/models.json")
        data = json.loads(config_path.read_text())

        entry = next((m for m in data["models"] if m["name"] == name), None)
        if entry is None:
            self.ctx.console.error(f"Modèle '{name}' introuvable.")
            return

        cfg = LLMConfig(
            model_name=entry["model_name"],
            temperature=entry.get("temperature", 0.2),
            max_tokens=entry.get("max_tokens", 512),
            extra=entry.get("extra", {}),
        )

        self.mm.register(
            name=name,
            backend=entry["backend"],
            config=cfg,
            tier=entry.get("tier", "core"),
            role=entry.get("role", "general"),
        )

        self.ctx.console.success(f"Modèle enregistré (lazy) : {name}")

    # ---------------------------------------------------------
    # SEARCH
    # ---------------------------------------------------------

    async def search(self, keyword: str):
        keyword = keyword.lower()
        matches = [
            name for name, entry in self.mm._registry.items()
            if keyword in name.lower()
            or keyword in entry["config"].model_name.lower()
            or keyword in str(entry["config"].extra).lower()
        ]

        if not matches:
            self.ctx.console.warning(f"Aucun modèle ne correspond à '{keyword}'.")
            return

        self.ctx.console.info(f"🔍 Modèles correspondant à '{keyword}' :")
        for m in matches:
            self.ctx.console.print(f" - {m}")

    # ---------------------------------------------------------
    # STATS
    # ---------------------------------------------------------

    async def stats(self):
        import psutil
        import torch

        ram_gb = psutil.virtual_memory().total / (1024**3)
        vram_gb = None
        if torch.cuda.is_available():
            props = torch.cuda.get_device_properties(0)
            vram_gb = props.total_memory / (1024**3)

        current = self.mm._current
        entry = self.mm._registry[current]

        self.ctx.console.info("📊 ForgeCode Model Stats")
        self.ctx.console.print(f"Modèle actif : {current}")
        self.ctx.console.print(f"Backend actif : {entry['backend']}")
        self.ctx.console.print(f"RAM totale : {ram_gb:.1f} Go")
        if vram_gb:
            self.ctx.console.print(f"VRAM GPU : {vram_gb:.1f} Go")
        else:
            self.ctx.console.print("GPU : Aucun GPU détecté")

    # ---------------------------------------------------------
    # PROFILE VRAM
    # ---------------------------------------------------------

    async def profile(self):
        import torch
        import gc

        if not torch.cuda.is_available():
            self.ctx.console.error("Aucun GPU détecté.")
            return

        self.ctx.console.info("Profilage VRAM…")

        results = []

        for name in self.mm.list_models():
            torch.cuda.empty_cache()
            gc.collect()

            before = torch.cuda.memory_allocated() / (1024**2)
            model = self.mm.get(name)
            after = torch.cuda.memory_allocated() / (1024**2)

            used = after - before
            results.append((name, used))

        self.ctx.console.print("\nVRAM utilisée par modèle :")
        for name, mb in results:
            self.ctx.console.print(f"{name}: {mb:.1f} MB")
