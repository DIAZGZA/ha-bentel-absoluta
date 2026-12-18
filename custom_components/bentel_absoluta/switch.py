"""Insertion-mode group switches and zone-bypass switches."""

from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from . import BentelAbsolutaConfigEntry
from .api import BentelAbsolutaApiClient
from .const import CONF_CODE, CONF_NAME, CONF_SERIAL, DOMAIN
from .coordinator import BentelAbsolutaCoordinator
from .entity import (
    BentelAbsolutaEntity,
    add_as_they_appear,
    all_zone_ids,
    find_zone,
    panel_device_info,
    zone_device_info,
)


async def async_setup_entry(hass: HomeAssistant, entry: BentelAbsolutaConfigEntry, async_add_entities: AddEntitiesCallback) -> None:
    coordinator: BentelAbsolutaCoordinator = entry.runtime_data.coordinator
    serial = entry.data[CONF_SERIAL]
    name = entry.data[CONF_NAME]

    entities: list[SwitchEntity] = [BentelAbsolutaLiveSwitch(coordinator, serial, name)]

    # Only present in armingLabels for a group that isn't "Disabled" in
    # the app (entry present = enabled button, absent = greyed-out
    # placeholder = no entity here).
    for group in coordinator.data.get("main", {}).get("armingLabels", {}):
        entities.append(BentelAbsolutaGroupSwitch(coordinator, serial, name, group))

    async_add_entities(entities)

    def bypassable(data: dict[str, Any]) -> dict[int, str]:
        return {
            zone_id: label
            for zone_id, label in all_zone_ids(data).items()
            if (zone := find_zone(data, zone_id)) and zone["bypassable"]
        }

    add_as_they_appear(
        coordinator,
        async_add_entities,
        bypassable,
        lambda key, label: [BentelAbsolutaZoneBypassSwitch(coordinator, serial, key, label)],
    )


class BentelAbsolutaLiveSwitch(BentelAbsolutaEntity, SwitchEntity):
    """Real-time zones for a few minutes. Turns itself off."""

    _attr_translation_key = "live"

    def __init__(self, coordinator: BentelAbsolutaCoordinator, serial: str, name: str) -> None:
        super().__init__(coordinator, f"{serial}:live")
        self._attr_device_info = panel_device_info(serial, name)

    @property
    def is_on(self) -> bool:
        return self.coordinator.live

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        """On the home network the view is always live: the card hides the button."""
        return {"always": bool(self.coordinator.entry.data.get(CONF_HOST))}

    async def async_turn_on(self, **kwargs) -> None:
        await self.coordinator.async_start_live()

    async def async_turn_off(self, **kwargs) -> None:
        await self.coordinator.async_stop_live()


class BentelAbsolutaGroupSwitch(BentelAbsolutaEntity, SwitchEntity):
    """One insertion-mode group (A-D) - `main.armingStatus[letter]`.

    This is a stateless *toggle* endpoint (arming and disarming the same
    group send the identical body) - there is no explicit-end-state
    form. turn_on/turn_off therefore compare against the state read in the
    very same session, to avoid an accidental flip in the wrong direction
    from a stale read.
    """

    _attr_translation_key = "group"

    def __init__(self, coordinator: BentelAbsolutaCoordinator, serial: str, name: str, group: str) -> None:
        super().__init__(coordinator, f"{serial}:group:{group}")
        self._serial = serial
        self._group = group
        self._attr_device_info = panel_device_info(serial, name)

    @property
    def name(self) -> str | None:
        return self.coordinator.data.get("main", {}).get("armingLabels", {}).get(self._group, self._group)

    @property
    def is_on(self) -> bool | None:
        return self.coordinator.data.get("main", {}).get("armingStatus", {}).get(self._group)

    async def _toggle_if_needed(self, target: bool) -> None:
        async def toggle(api: BentelAbsolutaApiClient, session_id: str) -> bool:
            if self.is_on == target:
                return False
            await api.put_group_arming(session_id, self._group)
            return True

        await self.coordinator.async_run_command(toggle)

    async def async_turn_on(self, **kwargs) -> None:
        await self._toggle_if_needed(True)

    async def async_turn_off(self, **kwargs) -> None:
        if self.coordinator.entry.options.get(CONF_CODE):
            # A switch cannot ask for the code, and this disarms partitions.
            raise ServiceValidationError(
                translation_domain=DOMAIN, translation_key="code_needs_alarm_entity"
            )
        await self._toggle_if_needed(False)


class BentelAbsolutaZoneBypassSwitch(BentelAbsolutaEntity, SwitchEntity):
    """`zoneBypass` - explicit end-state, unlike the group toggle above."""

    _attr_translation_key = "bypass"

    def __init__(self, coordinator: BentelAbsolutaCoordinator, serial: str, zone_id: int, label: str) -> None:
        super().__init__(coordinator, f"{serial}:zone:{zone_id}:bypass")
        self._zone_id = zone_id
        self._attr_device_info = zone_device_info(coordinator, serial, zone_id, label)

    @property
    def is_on(self) -> bool | None:
        zone = find_zone(self.coordinator.data, self._zone_id)
        return zone["bypass"] if zone else None

    async def async_turn_on(self, **kwargs) -> None:
        zone_id = self._zone_id
        await self.coordinator.async_run_command(lambda api, session_id: api.put_zone_bypass(session_id, zone_id, True))

    async def async_turn_off(self, **kwargs) -> None:
        zone_id = self._zone_id
        await self.coordinator.async_run_command(
            lambda api, session_id: api.put_zone_bypass(session_id, zone_id, False)
        )
