"""Panel notifications (armed, disarmed, alarm...) as an event entity."""

from __future__ import annotations

from typing import Any

from homeassistant.components.event import EventEntity
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.dispatcher import async_dispatcher_connect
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
        [BentelAbsolutaEvents(coordinator, entry.data[CONF_SERIAL], entry.data[CONF_NAME])]
    )


class BentelAbsolutaEvents(BentelAbsolutaEntity, EventEntity):
    """Each new notification, plus the panel's own recent history."""

    _attr_translation_key = "panel_event"
    _attr_event_types = ["armed", "disarmed", "alarm", "access", "other"]
    # The panel already keeps this list: no need to store it on every change.
    _unrecorded_attributes = frozenset({"recent"})

    def __init__(self, coordinator: BentelAbsolutaCoordinator, serial: str, name: str) -> None:
        super().__init__(coordinator, f"{serial}:events")
        self._attr_device_info = panel_device_info(serial, name)

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        self.async_on_remove(
            async_dispatcher_connect(
                self.hass, self.coordinator.event_signal, self._handle_panel_event
            )
        )

    @callback
    def _handle_panel_event(self, event: dict[str, Any]) -> None:
        details = {key: value for key, value in event.items() if key != "kind"}
        self._trigger_event(event["kind"], details)
        self.async_write_ha_state()

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"recent": self.coordinator.recent_events}
