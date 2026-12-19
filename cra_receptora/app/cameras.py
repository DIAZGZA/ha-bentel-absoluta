"""Photos of the cameras when an alarm goes off."""

from __future__ import annotations

import asyncio
import logging
import shutil
import time
from pathlib import Path
from typing import Any

from .core import Core
from .ha import HomeAssistant, in_order

_LOGGER = logging.getLogger("cra.camaras")
_SHOTS = (0, 3, 4, 6, 8)  # seconds between one round and the next
_MAX_CAMERAS = 6
_MIN_FREE = 500 * 1024 * 1024


class Cameras:
    def __init__(self, core: Core, ha: HomeAssistant, folder: Path) -> None:
        self._core, self._ha, self.folder = core, ha, folder
        self._busy: set[int] = set()
        self._tasks: set[asyncio.Task] = set()
        folder.mkdir(parents=True, exist_ok=True)
        core.listeners.append(self._on_core)

    async def _on_core(self, kind: str, data: dict[str, Any]) -> None:
        if kind == "purga":
            await self._clean()
        elif kind == "incidencia" and data["nueva"] and data["tipo"] == "alarma" and data["id"] not in self._busy:
            self._busy.add(data["id"])
            task = asyncio.create_task(self._shoot(dict(data)))
            self._tasks.add(task)
            task.add_done_callback(self._tasks.discard)

    async def _shoot(self, incident: dict[str, Any]) -> None:
        try:
            account = await self._core.store.run(self._core.store.account, incident["abonado_id"])
            if not account or not account["camaras"]:
                return
            cameras = in_order(account["camaras"], incident["zonas"])[:_MAX_CAMERAS]
            for wait in _SHOTS:
                await asyncio.sleep(wait)
                saved = await asyncio.gather(*(self._save(incident["id"], c) for c in cameras))
                if any(saved):
                    await self._core.tell("fotos", {"incidencia_id": incident["id"]})
        except Exception:  # a photo must never get in the way of an alarm
            _LOGGER.exception("Fallo al guardar las fotos")
        finally:
            self._busy.discard(incident["id"])

    async def _save(self, incident_id: int, entity: str) -> bool:
        photo = await self._ha.photo(entity)
        if not photo:
            return False
        kind, data = photo
        when = time.time()
        name = f"{incident_id}-{entity.removeprefix('camera.')[:60]}-{int(when * 1000)}.{kind}"

        def write() -> bool:
            if shutil.disk_usage(self.folder).free < _MIN_FREE:
                return False
            (self.folder / name).write_bytes(data)
            return True

        if not await asyncio.to_thread(write):
            _LOGGER.warning("Queda poco disco: no se guardan fotos")
            return False
        title = self._ha.cameras.get(entity, {}).get("nombre", entity)
        await self._core.store.run(self._core.store.add_photo, incident_id, entity, title, when, name)
        return True

    async def _clean(self) -> None:
        """Remove the files whose incident is no longer kept."""
        known = set(await self._core.store.run(self._core.store.photo_files))

        def remove() -> None:
            for path in self.folder.iterdir():
                if path.name not in known and time.time() - path.stat().st_mtime > 3600:
                    path.unlink(missing_ok=True)

        await asyncio.to_thread(remove)
