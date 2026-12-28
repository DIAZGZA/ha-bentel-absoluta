"""Backup and restore of the integration's own data.

What is worth keeping and cannot be read back from the panel: the floor plan
(the hand-placed sensors) and the options (camera mapping, recording
destinations, voice/Alexa, intervals). Exported as one JSON the browser
downloads, and imported back the same way.

The file carries camera passwords and the like, so it is only ever served to a
signed-in admin and downloaded straight to their machine - never written to
disk here.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import CONF_NAME, CONF_SERIAL, DOMAIN
from .plan import plan_store

_BACKUP_VERSION = 1


@callback
def async_register_backup(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, _ws_export)
    websocket_api.async_register_command(hass, _ws_import)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/backup/export"})
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_export(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Return every configured panel's plan and options, for the browser to save."""
    panels = []
    for entry in hass.config_entries.async_entries(DOMAIN):
        plan = await plan_store(hass, entry.entry_id).async_load() or {"floors": []}
        panels.append(
            {
                "entry_id": entry.entry_id,
                "serial": entry.data.get(CONF_SERIAL),
                "name": entry.data.get(CONF_NAME),
                "options": dict(entry.options),
                "plan": plan,
            }
        )
    connection.send_result(msg["id"], {"version": _BACKUP_VERSION, "panels": panels})


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/backup/import", vol.Required("data"): dict}
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_import(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Restore the plan and options onto the panels that still exist.

    A panel is matched by its config-entry id, or failing that by its serial, so
    a backup still restores after the integration was removed and set up again.
    """
    data = msg["data"]
    if not isinstance(data, dict) or data.get("version") != _BACKUP_VERSION:
        connection.send_error(msg["id"], websocket_api.ERR_INVALID_FORMAT, "Not a Bentel backup")
        return
    entries = hass.config_entries.async_entries(DOMAIN)
    by_id = {e.entry_id: e for e in entries}
    by_serial = {e.data.get(CONF_SERIAL): e for e in entries}
    restored = 0
    for panel in data.get("panels", []):
        if not isinstance(panel, dict):
            continue
        entry = by_id.get(panel.get("entry_id")) or by_serial.get(panel.get("serial"))
        if entry is None:
            continue
        plan = panel.get("plan")
        if isinstance(plan, dict) and isinstance(plan.get("floors"), list):
            await plan_store(hass, entry.entry_id).async_save({"floors": plan["floors"]})
        options = panel.get("options")
        if isinstance(options, dict):
            hass.config_entries.async_update_entry(entry, options=options)
        restored += 1
    connection.send_result(msg["id"], {"restored": restored})
