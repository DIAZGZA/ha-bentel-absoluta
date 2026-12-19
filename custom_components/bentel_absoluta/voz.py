"""How to talk to the house: which number the dashboard card calls.

The call is made by the browser or the phone, never by Home Assistant: through
SIP Core, another SIP app or the telephone. The panel answers it and asks for a
user PIN, which is typed for each call and stored nowhere.
"""

from __future__ import annotations

import re
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import CONF_VOICE, DOMAIN, VOICE_MODE, VOICE_NUMBER

# SIP Core takes only an extension; other SIP apps, an address as well.
MODES = {
    "ha": re.compile(r"[0-9*#]{1,20}"),
    "sip": re.compile(r"[\w.+*-]{1,40}(@[\w.-]{1,80}(:[0-9]{1,5})?)?", re.ASCII),
    "tel": re.compile(r"\+?[0-9]{2,20}"),
}


def valid(mode: str, number: str) -> bool:
    return mode in MODES and MODES[mode].fullmatch(number) is not None


@callback
def async_register_voice(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, _ws_get)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/voice/get", vol.Required("entry_id"): str})
@callback
def _ws_get(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    entry = hass.config_entries.async_get_entry(msg["entry_id"])
    if entry is None or entry.domain != DOMAIN:
        connection.send_error(msg["id"], websocket_api.ERR_NOT_FOUND, "Unknown panel")
        return
    voice = entry.options.get(CONF_VOICE) or {}
    connection.send_result(msg["id"], {"mode": voice.get(VOICE_MODE, ""), "number": voice.get(VOICE_NUMBER, "")})
