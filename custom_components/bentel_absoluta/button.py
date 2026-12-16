"""Button that reads the panel right away."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import BentelAbsolutaConfigEntry
from .const import CONF_NAME, CONF_SERIAL
from .coordinator import BentelAbsolutaCoordinator
from .entity import BentelAbsolutaEntity, panel_device_info


async def async_setup_entry(
    hass: HomeAssistant, entry: BentelAbsolutaConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data.coordinator
    async_add_entities(
        [BentelAbsolutaReadNow(coordinator, entry.data[CONF_SERIAL], entry.data[CONF_NAME])]
    )


class BentelAbsolutaReadNow(BentelAbsolutaEntity, ButtonEntity):
    """Full read without waiting for the next scheduled one."""

    _attr_translation_key = "read_now"

    def __init__(self, coordinator: BentelAbsolutaCoordinator, serial: str, name: str) -> None:
        super().__init__(coordinator, f"{serial}:read_now")
        self._attr_device_info = panel_device_info(serial, name)

    @property
    def available(self) -> bool:
        """Also useful to recover a panel that stopped answering."""
        return True

    async def async_press(self) -> None:
        await self.coordinator.async_read_now()
