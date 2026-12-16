"""Floor plans of the house, with the place of each sensor.

Kept in Home Assistant's private storage and served only to signed-in users,
unlike anything under /local: a plan with its alarm sensors is sensitive.
"""

from __future__ import annotations

from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store

from .const import DOMAIN

_IMAGE = vol.All(
    str,
    vol.Length(max=1_500_000),
    vol.Match(r"^data:image/(png|jpeg|webp|svg\+xml);base64,[A-Za-z0-9+/=]+$"),
)
_SHARE = vol.All(vol.Coerce(float), vol.Range(min=0, max=1))
_ITEM = {
    # A zone's device id, "keypad", "siren" or any entity id.
    vol.Required("id"): vol.All(str, vol.Length(min=1, max=255)),
    vol.Required("x"): _SHARE,
    vol.Required("y"): _SHARE,
}
_FLOORS = vol.All(
    [
        {
            vol.Required("name"): vol.All(str, vol.Length(max=60)),
            vol.Required("image"): _IMAGE,
            vol.Required("items"): vol.All([_ITEM], vol.Length(max=200)),
        }
    ],
    vol.Length(max=8),
)


def plan_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    return Store(hass, 1, f"{DOMAIN}_{entry_id}_plan", private=True)


@callback
def async_register_plan(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, _ws_get)
    websocket_api.async_register_command(hass, _ws_save)


def _known(hass: HomeAssistant, entry_id: str) -> bool:
    entry = hass.config_entries.async_get_entry(entry_id)
    return entry is not None and entry.domain == DOMAIN


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/plan/get", vol.Required("entry_id"): str}
)
@websocket_api.async_response
async def _ws_get(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    if not _known(hass, msg["entry_id"]):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown panel")
        return
    data = await plan_store(hass, msg["entry_id"]).async_load()
    connection.send_result(msg["id"], data or {"floors": []})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/plan/save",
        vol.Required("entry_id"): str,
        vol.Required("floors"): _FLOORS,
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def _ws_save(
    hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]
) -> None:
    if not _known(hass, msg["entry_id"]):
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown panel")
        return
    await plan_store(hass, msg["entry_id"]).async_save({"floors": msg["floors"]})
    connection.send_result(msg["id"])
