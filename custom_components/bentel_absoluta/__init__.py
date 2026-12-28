"""The Bentel Absoluta integration.

This file stays thin by design: build the API client + coordinator, run
the first refresh, store both on entry.runtime_data, forward to
platforms. No business logic belongs here - see api.py/coordinator.py.
"""

from __future__ import annotations

from dataclasses import dataclass

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.typing import ConfigType

from .alexa import AlexaCall
from .api import BentelAbsolutaApiClient
from .backup import async_register_backup
from .bridge import BridgeCoordinator
from .const import CONF_BRIDGE_TOKEN, CONF_CLIENT_ID, CONF_NAME, CONF_SERIAL, DOMAIN
from .coordinator import BentelAbsolutaCoordinator, cleared_store, sync_store
from .frontend import async_register_card, async_register_panel, async_tidy_sidebar
from .grabacion import GestorGrabacion
from .local import LocalCoordinator, modes_store
from .plan import async_register_plan, plan_store
from .voz import async_register_voice

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

PLATFORMS: list[Platform] = [
    Platform.ALARM_CONTROL_PANEL,
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.EVENT,
    Platform.SENSOR,
    Platform.SWITCH,
]


@dataclass
class BentelAbsolutaData:
    """Data stored on entry.runtime_data."""

    api: BentelAbsolutaApiClient
    coordinator: BentelAbsolutaCoordinator
    gestor_grabacion: GestorGrabacion | None = None
    alexa: AlexaCall | None = None


type BentelAbsolutaConfigEntry = ConfigEntry[BentelAbsolutaData]


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Make the dashboard card and the unified "Bentel" side panel available."""
    await async_register_card(hass)
    await async_register_panel(hass)
    async_register_plan(hass)
    async_register_backup(hass)
    async_register_voice(hass)
    # Move the CRA/ABS add-ons under the single panel (best-effort, once).
    hass.async_create_task(async_tidy_sidebar(hass))
    return True


async def async_setup_entry(hass: HomeAssistant, entry: BentelAbsolutaConfigEntry) -> bool:
    coordinator: BentelAbsolutaCoordinator
    if entry.data.get(CONF_BRIDGE_TOKEN):
        # Read through the BOSS ABS Install add-on, which holds the one session.
        coordinator = BridgeCoordinator(hass, entry)
    elif entry.data.get(CONF_HOST):
        coordinator = LocalCoordinator(hass, entry)
    else:
        session = async_get_clientsession(hass)
        api = BentelAbsolutaApiClient(session, entry.data[CONF_CLIENT_ID])
        coordinator = BentelAbsolutaCoordinator(hass, entry, api)

    await coordinator.async_load_cleared()
    await coordinator.async_setup()
    await coordinator.async_config_entry_first_refresh()

    entry.runtime_data = BentelAbsolutaData(api=coordinator.api, coordinator=coordinator)
    # Partitions and zones hang from this device, so it has to exist first.
    panel = dr.async_get(hass).async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, entry.data[CONF_SERIAL])},
        name=entry.data[CONF_NAME],
        manufacturer="Bentel",
        model="Absoluta",
    )
    coordinator.panel_device_id = panel.id

    # Record the mapped camera and send the clip out when a zone goes into alarm.
    gestor = GestorGrabacion(hass, entry, coordinator)
    entry.async_on_unload(gestor.start())
    entry.runtime_data.gestor_grabacion = gestor

    # Ask an Echo to call a contact.
    alexa = AlexaCall(hass, entry, coordinator)
    entry.async_on_unload(alexa.start())
    entry.runtime_data.alexa = alexa

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: BentelAbsolutaConfigEntry) -> bool:
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)


async def async_remove_entry(hass: HomeAssistant, entry: BentelAbsolutaConfigEntry) -> None:
    """Leave nothing behind when the panel is removed."""
    await plan_store(hass, entry.entry_id).async_remove()
    await sync_store(hass, entry.entry_id).async_remove()
    await modes_store(hass, entry.entry_id).async_remove()
    await cleared_store(hass, entry.entry_id).async_remove()
