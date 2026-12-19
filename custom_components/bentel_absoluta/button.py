"""Buttons: read the panel right away and clear past notifications and alarms."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import BentelAbsolutaConfigEntry
from .const import CONF_NAME, CONF_SERIAL
from .coordinator import BentelAbsolutaCoordinator
from .entity import BentelAbsolutaEntity, panel_device_info
from .local import LocalCoordinator


async def async_setup_entry(
    hass: HomeAssistant, entry: BentelAbsolutaConfigEntry, async_add_entities: AddEntitiesCallback
) -> None:
    coordinator = entry.runtime_data.coordinator
    device = (entry.data[CONF_SERIAL], entry.data[CONF_NAME])
    buttons: list[ButtonEntity] = [
        BentelAbsolutaReadNow(coordinator, *device),
        BentelAbsolutaClearEvents(coordinator, *device),
    ]
    # The cloud has no known order for this one.
    if isinstance(coordinator, LocalCoordinator):
        buttons.append(BentelAbsolutaClearMemory(coordinator, *device))
    async_add_entities(buttons)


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


class BentelAbsolutaClearEvents(BentelAbsolutaEntity, ButtonEntity):
    """Empties the list of notifications. The panel keeps its own log."""

    _attr_translation_key = "clear_events"

    def __init__(self, coordinator: BentelAbsolutaCoordinator, serial: str, name: str) -> None:
        super().__init__(coordinator, f"{serial}:clear_events")
        self._attr_device_info = panel_device_info(serial, name)

    async def async_press(self) -> None:
        await self.coordinator.async_clear_events()


class BentelAbsolutaClearMemory(BentelAbsolutaEntity, ButtonEntity):
    """Clears the alarm memory of the panel itself."""

    _attr_translation_key = "clear_alarm_memory"
    coordinator: LocalCoordinator

    def __init__(self, coordinator: LocalCoordinator, serial: str, name: str) -> None:
        super().__init__(coordinator, f"{serial}:clear_alarm_memory")
        self._attr_device_info = panel_device_info(serial, name)

    async def async_press(self) -> None:
        await self.coordinator.async_clear_alarm_memory()
