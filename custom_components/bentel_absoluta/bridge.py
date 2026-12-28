"""Bridge connection: read the panel through the BOSS ABS Install add-on.

The Absoluta panel allows only one ITv2 session at a time. In bridge mode the
integration does NOT open its own session: it reads the state and sends the
arm/disarm/bypass/clear commands through the add-on's REST bridge, which is the
one holding that single session. This lets the add-on, this integration and the
CRA receptora all run at the same time.

Same data, commands and events shape as the other coordinators, so every entity,
the plan and the automations stay exactly as they are when switching modes.
"""

from __future__ import annotations

import logging
import os
from collections import Counter
from datetime import timedelta
from typing import Any

from aiohttp import ClientError, ClientSession, ClientTimeout
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.update_coordinator import UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    ARMING_AWAY,
    ARMING_DISARM,
    ARMING_NO_DELAY,
    ARMING_STAY,
    BRIDGE_ADDON_SUFFIX,
    CONF_BRIDGE_TOKEN,
    CONF_BRIDGE_URL,
    CONF_SYNC_INTERVAL,
    DEFAULT_BRIDGE_INTERVAL,
    DEFAULT_BRIDGE_PORT,
    DOMAIN,
    ZONE_STATUS_ALARM,
    ZONE_STATUS_BYPASSED,
    ZONE_STATUS_OK,
    ZONE_STATUS_OPEN,
)
from .coordinator import BentelAbsolutaCoordinator, Command

_LOGGER = logging.getLogger(__name__)

_SUPERVISOR = "http://supervisor"
# The cloud counts zones/partitions from 0, the panel (and the add-on) from 1.
_DEFAULT_SHIFT = -1
# How the integration's arming enum maps to the add-on's /api/arm "mode".
_MODES = {ARMING_STAY: "stay", ARMING_AWAY: "away", ARMING_NO_DELAY: "night"}


class BridgeError(HomeAssistantError):
    """The add-on bridge could not be reached or refused the request."""


class BridgeAuthError(BridgeError):
    """The bridge token was rejected."""


async def async_discover_base(
    session: ClientSession, explicit_url: str | None = None
) -> str | None:
    """Where to reach the add-on bridge.

    1) the URL the user typed, if any; 2) otherwise the add-on's IP on the
    Supervisor network, found with the integration's own Supervisor token (no
    manual configuration). Home Assistant Core always has that token on a
    supervised/HAOS install, which is the only place the add-on can run.
    """
    if explicit_url:
        return explicit_url.rstrip("/")
    token = os.environ.get("SUPERVISOR_TOKEN") or os.environ.get("HASSIO_TOKEN")
    if not token:
        return None
    headers = {"Authorization": f"Bearer {token}"}
    timeout = ClientTimeout(total=8)
    try:
        async with session.get(f"{_SUPERVISOR}/addons", headers=headers, timeout=timeout) as resp:
            addons = (await resp.json()).get("data", {}).get("addons", [])
        slug = next(
            (a["slug"] for a in addons if str(a.get("slug", "")).endswith(BRIDGE_ADDON_SUFFIX)),
            None,
        )
        if not slug:
            return None
        async with session.get(
            f"{_SUPERVISOR}/addons/{slug}/info", headers=headers, timeout=timeout
        ) as resp:
            ip_address = (await resp.json()).get("data", {}).get("ip_address")
        if ip_address:
            return f"http://{ip_address}:{DEFAULT_BRIDGE_PORT}"
    except (ClientError, TimeoutError, ValueError, KeyError) as err:
        _LOGGER.debug("Could not locate the BOSS ABS Install add-on: %s", err)
    return None


async def async_check_bridge(session: ClientSession, url: str, token: str) -> None:
    """Config-flow validation: find the add-on and read its state once.

    Raises BridgeAuthError (bad/missing token) or BridgeError (not found or
    unreachable). Changes nothing on the panel.
    """
    base = await async_discover_base(session, url or None)
    if not base:
        raise BridgeError("add-on not found")
    headers = {"X-Bridge-Token": token}
    try:
        async with session.get(
            f"{base}/api/state", headers=headers, timeout=ClientTimeout(total=12)
        ) as resp:
            if resp.status in (401, 403):
                raise BridgeAuthError("token rejected")
            if resp.status != 200:
                raise BridgeError(f"status {resp.status}")
            body = await resp.json(content_type=None)
    except (ClientError, TimeoutError) as err:
        raise BridgeError(str(err)) from err
    if not isinstance(body, dict):
        raise BridgeError("bad response")


class BridgeApi:
    """The arm/disarm/bypass commands, sent to the add-on's REST bridge.

    Mirrors the cloud/local API surface so the entities do not know or care
    which coordinator they are talking to.
    """

    def __init__(self, coordinator: BridgeCoordinator) -> None:
        self._coordinator = coordinator

    async def put_global_arming(self, session_id: str, value: bool) -> None:
        if value:
            await self._coordinator.send("POST", "/api/arm", {"partition": 0, "mode": "away"})
        else:
            await self._coordinator.send("POST", "/api/disarm", {"partition": 0})

    async def put_partition_arming(self, session_id: str, partition_id: int, mode: int) -> None:
        partition = partition_id - self._coordinator.partition_shift
        if mode == ARMING_DISARM:
            await self._coordinator.send("POST", "/api/disarm", {"partition": partition})
        else:
            await self._coordinator.send(
                "POST", "/api/arm", {"partition": partition, "mode": _MODES.get(mode, "away")}
            )

    async def put_group_arming(self, session_id: str, group: str) -> None:
        # Custom arming groups are not exposed over the bridge; no group switch
        # is ever created in bridge mode, so this is never actually called.
        raise HomeAssistantError(translation_domain=DOMAIN, translation_key="command_refused")

    async def put_zone_bypass(self, session_id: str, zone_id: int, value: bool) -> None:
        zone = zone_id - self._coordinator.zone_shift
        # Each bypass makes the add-on log out and reconnect its ITv2 session.
        await self._coordinator.send(
            "POST", "/api/bypass", {"zone": zone, "bypass": value}, timeout=180
        )


class BridgeCoordinator(BentelAbsolutaCoordinator):
    """Polls the add-on bridge and publishes the same state every entity reads."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, entry, BridgeApi(self))  # type: ignore[arg-type]
        interval = entry.options.get(CONF_SYNC_INTERVAL, DEFAULT_BRIDGE_INTERVAL)
        self.update_interval = timedelta(seconds=max(int(interval), 3))
        self.token = entry.data[CONF_BRIDGE_TOKEN]
        self._explicit_url = (entry.data.get(CONF_BRIDGE_URL) or "").strip() or None
        self._session = async_get_clientsession(hass)
        self._base: str | None = None
        self.zone_shift = _DEFAULT_SHIFT
        self.partition_shift = _DEFAULT_SHIFT
        self._groups: list[str] = []
        self._aligned = False

    async def async_setup(self) -> None:
        """Nothing to register: the add-on holds the session; we only poll it."""

    # ---- discovery + transport ----

    async def _base_url(self) -> str:
        if not self._base:
            self._base = await async_discover_base(self._session, self._explicit_url)
        if not self._base:
            raise UpdateFailed("The BOSS ABS Install add-on could not be found")
        return self._base

    async def send(
        self, method: str, path: str, payload: dict[str, Any], timeout: float = 20
    ) -> dict[str, Any]:
        """Send one command, turning any failure into a readable HomeAssistantError."""
        try:
            base = await self._base_url()
        except UpdateFailed as err:
            raise self._error("bridge_not_found") from err
        headers = {"X-Bridge-Token": self.token}
        try:
            async with self._session.request(
                method, f"{base}{path}", json=payload, headers=headers,
                timeout=ClientTimeout(total=timeout),
            ) as resp:
                body = await resp.json(content_type=None)
                if resp.status in (401, 403) and not (
                    isinstance(body, dict) and body.get("error") == "arming disabled"
                ):
                    raise self._error("bridge_token")
                if isinstance(body, dict) and body.get("error") == "arming disabled":
                    raise self._error("arming_disabled")
                if resp.status != 200 or (isinstance(body, dict) and body.get("error")):
                    message = body.get("error") if isinstance(body, dict) else str(body)
                    if message and "zona" in str(message).lower():
                        raise self._error("refused_open_zones", zones=str(message))
                    raise self._error("command_refused")
                return body if isinstance(body, dict) else {}
        except HomeAssistantError:
            raise
        except (ClientError, TimeoutError, ValueError) as err:
            self._base = None  # force a fresh discovery next time
            raise self._error("command_failed") from err

    def _error(self, key: str, **placeholders: str) -> HomeAssistantError:
        return HomeAssistantError(
            translation_domain=DOMAIN, translation_key=key, translation_placeholders=placeholders
        )

    # ---- reading the state ----

    async def _async_update_data(self) -> dict[str, Any]:
        base = await self._base_url()
        headers = {"X-Bridge-Token": self.token}
        try:
            async with self._session.get(
                f"{base}/api/state", headers=headers, timeout=ClientTimeout(total=12)
            ) as resp:
                if resp.status in (401, 403):
                    raise UpdateFailed("The add-on rejected the bridge token")
                if resp.status != 200:
                    raise UpdateFailed(f"The add-on answered {resp.status}")
                state = await resp.json(content_type=None)
        except (ClientError, TimeoutError, ValueError) as err:
            self._base = None
            raise UpdateFailed(f"Could not read the add-on bridge: {err}") from err
        if not isinstance(state, dict):
            raise UpdateFailed("The add-on bridge gave an unexpected answer")

        self._align_numbers(state)
        data = self._read(state)
        if not data["status"]["partitionIds"]:
            raise UpdateFailed("The add-on has not read the panel yet")
        self.last_read = dt_util.utcnow()
        return data

    def _align_numbers(self, state: dict[str, Any]) -> None:
        """Give each zone the number it already had, whatever mode wrote it.

        A wrong number would put a sensor in another one's place on the plan, so
        the shift is taken from the names of the devices already created rather
        than assumed. Runs once, when the first state with labels arrives.
        """
        if self._aligned:
            return
        zone_labels = {int(z["id"]): str(z.get("label") or "").strip() for z in state.get("zones", {}).values()}
        part_labels = {int(p["id"]): str(p.get("label") or "").strip() for p in state.get("partitions", {}).values()}
        if not zone_labels and not part_labels:
            return
        known: dict[str, dict[int, str]] = {"zone": {}, "partition": {}}
        for device in dr.async_entries_for_config_entry(dr.async_get(self.hass), self.entry.entry_id):
            for identifier in device.identifiers:
                parts = identifier[1].rsplit(":", 2)
                if len(parts) == 3 and parts[1] in known and parts[2].isdecimal():
                    known[parts[1]][int(parts[2])] = (device.name or "").strip()
        self.zone_shift = self._shift(known["zone"], zone_labels)
        self.partition_shift = self._shift(known["partition"], part_labels)
        self._aligned = True

    def _shift(self, known: dict[int, str], labels: dict[int, str]) -> int:
        votes = Counter(
            shift
            for number, label in labels.items()
            for shift in (-1, 0)
            if label and known.get(number + shift) == label
        )
        return max((-1, 0), key=lambda shift: votes[shift]) if votes else _DEFAULT_SHIFT

    @staticmethod
    def _arming(partition: dict[str, Any]) -> int:
        if not partition.get("armed"):
            return ARMING_AWAY if partition.get("exit_delay") else ARMING_DISARM
        if partition.get("stay") and not partition.get("away"):
            return ARMING_STAY
        return ARMING_AWAY

    @staticmethod
    def _zone_state(zone: dict[str, Any]) -> int:
        if zone.get("alarm"):
            return ZONE_STATUS_ALARM
        if zone.get("bypassed"):
            return ZONE_STATUS_BYPASSED
        return ZONE_STATUS_OPEN if zone.get("open") else ZONE_STATUS_OK

    @staticmethod
    def _partition_state(partition: dict[str, Any]) -> int:
        if partition.get("alarm"):
            return ZONE_STATUS_ALARM
        # The add-on's `ready` already accounts for open zones in the partition.
        return ZONE_STATUS_OPEN if not partition.get("ready") else ZONE_STATUS_OK

    def _read(self, state: dict[str, Any]) -> dict[str, Any]:
        partitions = sorted(state.get("partitions", {}).values(), key=lambda p: int(p["id"]))
        zones = sorted(state.get("zones", {}).values(), key=lambda z: int(z["id"]))
        arming = [self._arming(p) for p in partitions]
        warnings = len(state.get("troubles") or []) + sum(
            bool(z.get("tamper") or z.get("fault") or z.get("low_battery")) for z in zones
        )
        return {
            "main": {
                "globalArmingStatus": all(a != ARMING_DISARM for a in arming) if arming else None,
                "alarmNum": sum(1 for p in partitions if p.get("alarm")),
                "warningNum": warnings,
                "installerRemoteAccess": None,
                "armingLabels": {},
                "armingStatus": {},
            },
            "settings": {},
            "scenario": {},
            "alarm": {},
            "status": {
                "partitionIds": [int(p["id"]) + self.partition_shift for p in partitions],
                "partitionLabels": [str(p.get("label") or "").strip() for p in partitions],
                "partitionStatus": [self._partition_state(p) for p in partitions],
                "armingStatus": arming,
                "zones": [
                    {
                        "zoneIds": [int(z["id"]) + self.zone_shift for z in zones],
                        "zoneLabels": [str(z.get("label") or "").strip() for z in zones],
                        "zoneStatus": [self._zone_state(z) for z in zones],
                        "zoneBypass": [bool(z.get("bypassed")) for z in zones],
                        "zoneBypassable": [True] * len(zones),
                    }
                ],
            },
        }

    # ---- commands ----

    async def async_run_command(self, action: Command) -> None:
        """Send one arm/disarm/bypass, then read the new state right away."""
        await action(self.api, "")
        await self.async_request_refresh()

    async def async_read_now(self) -> None:
        await self.async_request_refresh()

    async def async_clear_alarm_memory(self) -> None:
        """Ask the panel, through the add-on, to forget past alarms."""
        await self.send("POST", "/api/clear", {"action": "alarm_memory"})
        await self.async_request_refresh()

    def partitions_in_group(self, group: str) -> list[int]:
        return []

    # ---- live view: a 5-second poll is as live as it gets here ----

    @property
    def live(self) -> bool:
        return False

    @property
    def live_connected(self) -> bool:
        return False

    async def async_start_live(self) -> None:
        self.async_update_listeners()

    async def async_stop_live(self) -> None:
        self.async_update_listeners()
