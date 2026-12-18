"""Diagnostics support - meant to be attached to public issues, so the PIN,
the code, the clientId, the chosen name and the panel serial are removed.
"""

from __future__ import annotations

from typing import Any

from homeassistant.components.diagnostics import REDACTED, async_redact_data
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant

from . import BentelAbsolutaConfigEntry
from .const import CONF_CLIENT_ID, CONF_CODE, CONF_NAME, CONF_PIN, CONF_SERIAL

TO_REDACT = {CONF_PIN, CONF_CLIENT_ID, CONF_SERIAL, CONF_NAME, CONF_CODE, CONF_HOST}


def _without(value: Any, secret: str) -> Any:
    """Remove `secret` from any text, wherever the panel may have put it."""
    if isinstance(value, dict):
        return {_without(k, secret): _without(v, secret) for k, v in value.items()}
    if isinstance(value, list):
        return [_without(v, secret) for v in value]
    return value.replace(secret, REDACTED) if isinstance(value, str) else value


async def async_get_config_entry_diagnostics(
    hass: HomeAssistant, entry: BentelAbsolutaConfigEntry
) -> dict[str, Any]:
    coordinator = entry.runtime_data.coordinator
    return {
        "connection": "local" if entry.data.get(CONF_HOST) else "cloud",
        "entry_data": async_redact_data(dict(entry.data), TO_REDACT),
        "entry_options": async_redact_data(dict(entry.options), TO_REDACT),
        "coordinator_data": _without(coordinator.data, entry.data[CONF_SERIAL]),
        "last_read": coordinator.last_read.isoformat() if coordinator.last_read else None,
        "tier1_failures": coordinator.tier1_failures,
        "tier2_failures": coordinator.tier2_failures,
    }
