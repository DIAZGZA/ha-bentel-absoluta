"""Ask an Echo to call a contact when the alarm goes off.

Home Assistant has no "make a call" action for Alexa. What both Alexa
integrations offer is to send a phrase as if it had been said to the speaker,
so the call is as good as that phrase: nothing tells us whether it was made.
"""

from __future__ import annotations

import logging
import time
from collections.abc import Callable

from homeassistant.const import STATE_UNAVAILABLE
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import entity_registry as er

from .const import ALEXA_COMMAND, ALEXA_ENABLED, ALEXA_ENTITY, CONF_ALEXA, DOMAIN, ZONE_STATUS_ALARM
from .grabacion import zonas_en_alarma

_LOGGER = logging.getLogger(__name__)
_AGAIN = 120  # seconds before another alarm may call again


def in_alarm(data: dict) -> bool:
    """Whether any zone or partition is in alarm."""
    partitions = (data.get("status") or {}).get("partitionStatus") or []
    return ZONE_STATUS_ALARM in partitions or bool(zonas_en_alarma(data))


class AlexaCall:
    """Calls once when an alarm starts, however many zones join it later."""

    def __init__(self, hass: HomeAssistant, entry, coordinator) -> None:
        self.hass = hass
        self.entry = entry
        self.coordinator = coordinator
        self._alarm = False
        self._last: float | None = None

    def _config(self) -> dict:
        return self.entry.options.get(CONF_ALEXA) or {}

    @property
    def configured(self) -> bool:
        config = self._config()
        return bool(config.get(ALEXA_ENTITY) and config.get(ALEXA_COMMAND))

    def start(self) -> Callable[[], None]:
        """An alarm that was already there before starting does not call."""
        self._alarm = in_alarm(self.coordinator.data or {})
        return self.coordinator.async_add_listener(self._updated)

    @callback
    def _updated(self) -> None:
        before, self._alarm = self._alarm, in_alarm(self.coordinator.data or {})
        if before or not self._alarm or not self.configured or not self._config().get(ALEXA_ENABLED):
            return
        now = time.monotonic()
        if self._last is not None and now - self._last < _AGAIN:
            return
        self._last = now
        self.hass.async_create_task(self._call_on_alarm())

    async def _call_on_alarm(self) -> None:
        try:
            await self.async_call()
        except Exception as err:  # noqa: BLE001 - an extra must never disturb the alarm
            _LOGGER.error("Alexa could not be asked to call: %s", err)

    async def async_call(self) -> None:
        """Send the phrase to the Echo."""
        config = self._config()
        entity_id, command = config[ALEXA_ENTITY], config[ALEXA_COMMAND]
        state = self.hass.states.get(entity_id)
        # Home Assistant skips unavailable entities without a word.
        if state is None or state.state == STATE_UNAVAILABLE:
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key="alexa_unavailable")
        found = er.async_get(self.hass).async_get(entity_id)
        if found and found.platform == "alexa_devices":
            await self.hass.services.async_call(
                "alexa_devices",
                "send_text_command",
                {"device_id": found.device_id, "text_command": command},
                blocking=True,
            )
            return
        await self.hass.services.async_call(
            "media_player",
            "play_media",
            {"entity_id": entity_id, "media_content_type": "custom", "media_content_id": command},
            blocking=True,
        )
