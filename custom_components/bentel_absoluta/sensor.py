"""Panel sensors: warnings, open zones and time of the last full read.

The warning count is raw - not split into tamper/battery/mains-loss, since
`settings.enabledSubtypes`/`warningNum`'s per-condition mapping isn't
confirmed yet.
"""

from __future__ import annotations

from datetime import datetime
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import BentelAbsolutaConfigEntry
from .const import CONF_NAME, CONF_SERIAL, ZONE_STATUS_BYPASSED, ZONE_STATUS_OK
from .coordinator import BentelAbsolutaCoordinator
from .entity import BentelAbsolutaEntity, all_zone_ids, find_zone, panel_device_info


async def async_setup_entry(hass: HomeAssistant, entry: BentelAbsolutaConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: BentelAbsolutaCoordinator = entry.runtime_data.coordinator
    panel = (coordinator, entry.data[CONF_SERIAL], entry.data[CONF_NAME])
    async_add_entities(
        [
            BentelAbsolutaWarningCount(*panel),
            BentelAbsolutaOpenZones(*panel),
            BentelAbsolutaLastRead(*panel),
        ]
    )


class BentelAbsolutaWarningCount(BentelAbsolutaEntity, SensorEntity):
    """`main.warningNum`."""

    _attr_translation_key = "warning_count"
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: BentelAbsolutaCoordinator, serial: str, name: str) -> None:
        super().__init__(coordinator, f"{serial}:warning_count")
        self._attr_device_info = panel_device_info(serial, name)

    @property
    def native_value(self) -> int | None:
        return self.coordinator.data.get("main", {}).get("warningNum")


class BentelAbsolutaOpenZones(BentelAbsolutaEntity, SensorEntity):
    """How many zones are open, and which ones."""

    _attr_translation_key = "open_zones"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: BentelAbsolutaCoordinator, serial: str, name: str) -> None:
        super().__init__(coordinator, f"{serial}:open_zones")
        self._attr_device_info = panel_device_info(serial, name)

    def _open(self) -> list[str]:
        data = self.coordinator.data
        return [
            label
            for zone_id, label in all_zone_ids(data).items()
            if (zone := find_zone(data, zone_id))
            and zone["status"] not in (ZONE_STATUS_OK, ZONE_STATUS_BYPASSED)
        ]

    @property
    def native_value(self) -> int:
        return len(self._open())

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        return {"zones": self._open()}


class BentelAbsolutaLastRead(BentelAbsolutaEntity, SensorEntity):
    """When the zones and partitions were last read from the panel."""

    _attr_translation_key = "last_read"
    _attr_device_class = SensorDeviceClass.TIMESTAMP
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, coordinator: BentelAbsolutaCoordinator, serial: str, name: str) -> None:
        super().__init__(coordinator, f"{serial}:last_read")
        self._attr_device_info = panel_device_info(serial, name)

    @property
    def available(self) -> bool:
        """Most useful precisely when the panel stops answering."""
        return True

    @property
    def native_value(self) -> datetime | None:
        return self.coordinator.last_read
