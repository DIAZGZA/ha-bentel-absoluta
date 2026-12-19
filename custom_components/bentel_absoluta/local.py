"""Local connection: the panel's own ABS-IP module, without the cloud.

Same data, commands and events as the cloud coordinator, so every entity, the
plan and the automations stay as they are when switching from one to the other.
The protocol itself lives in `itv2/`, by valerix85 (MIT, see itv2/LICENSE).
"""

from __future__ import annotations

from collections import Counter
from collections.abc import Sequence
from datetime import timedelta
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST, CONF_PORT, EVENT_HOMEASSISTANT_STOP
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import (
    ConfigEntryAuthFailed,
    ConfigEntryNotReady,
    HomeAssistantError,
)
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import UpdateFailed
from homeassistant.util import dt as dt_util

from .const import (
    ARMING_AWAY,
    ARMING_DISARM,
    ARMING_NO_DELAY,
    ARMING_STAY,
    DEFAULT_LOCAL_PORT,
    DOMAIN,
    ZONE_STATUS_ALARM,
    ZONE_STATUS_BYPASSED,
    ZONE_STATUS_OK,
    ZONE_STATUS_OPEN,
)
from .coordinator import (
    _EVENT_ACCESS,
    _EVENT_ALARM,
    _EVENT_ARMED,
    _EVENT_DISARMED,
    _RECENT_EVENTS,
    BentelAbsolutaCoordinator,
    Command,
    describe_event,
)
from .itv2.client import (
    AbsolutaClient,
    AuthenticationFailed,
    CommandFailed,
    ITv2Error,
    PartiallyArmed,
)
from .itv2.const import ArmMode, UserActivity
from .itv2.events import IGNORABLE_EVENTS

# The panel's log codes that mean the same as a cloud notification.
_LOG_KINDS = {
    0x0033: _EVENT_ARMED,  # quick arming
    0x004A: _EVENT_ARMED,  # arming forced
    0x004D: _EVENT_ARMED,  # arming done
    0x0066: _EVENT_DISARMED,
    0x0015: _EVENT_ACCESS,
}
_LAST_READ_EVERY = timedelta(seconds=60)
# Requests to arm or disarm: the panel logs their result right after them.
_REQUESTS = {*range(0x05, 0x0C), *range(0x3F, 0x44), 0x69}
_NOISE = ("receipts", "datetime", "phone", "queued")
_TEXTS = {
    "es": {
        _EVENT_ARMED: "Armado",
        _EVENT_DISARMED: "Desarmado",
        _EVENT_ACCESS: "Código válido",
        _EVENT_ALARM: "Alarma",
    },
    "en": {
        _EVENT_ARMED: "Armed",
        _EVENT_DISARMED: "Disarmed",
        _EVENT_ACCESS: "Valid code",
        _EVENT_ALARM: "Alarm",
    },
}
_MODES = {
    ARMING_STAY: ArmMode.STAY,
    ARMING_AWAY: ArmMode.AWAY,
    ARMING_NO_DELAY: ArmMode.INSTANT_STAY,
}
# Other entries worth reading in Spanish; the rest keep the panel's English text.
_OTHER_TEXTS_ES = {
    0x0013: "Código no válido",
    0x0044: "Armado rechazado",
    0x0067: "Desarmado rechazado",
    0x4000: "Zona anulada",
    0x4001: "Zona reactivada",
    0x4002: "Zona anulada",
    0x4802: "Zona reactivada",
    0x006A: "No se pudo armar",
    0x301A: "Sin corriente eléctrica",
    0x381A: "Vuelve la corriente eléctrica",
    0x3016: "Batería de la central baja",
    0x305D: "Fallo de comunicación IP",
    0x305E: "Fallo de la red IP",
    0x306D: "Receptora principal perdida",
}
# The cloud counts zones and partitions from 0 and the panel itself from 1.
_DEFAULT_SHIFT = -1


def modes_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    """Remembers the mode each partition was armed with."""
    return Store(hass, 1, f"{DOMAIN}_{entry_id}_modes")


class LocalApi:
    """The cloud client's commands, sent straight to the panel."""

    def __init__(self, coordinator: LocalCoordinator) -> None:
        self._coordinator = coordinator

    async def put_global_arming(self, session_id: str, value: bool) -> None:
        client = self._coordinator.client
        await (client.arm(0) if value else client.disarm(0))

    async def put_partition_arming(self, session_id: str, partition_id: int, mode: int) -> None:
        client = self._coordinator.client
        partition = partition_id - self._coordinator.partition_shift
        if mode == ARMING_DISARM:
            await client.disarm(partition)
        else:
            await client.arm(partition, _MODES[mode])

    async def put_group_arming(self, session_id: str, group: str) -> None:
        """A toggle, like the cloud's."""
        client = self._coordinator.client
        armed = self._coordinator.partitions_in_group(group)
        if not armed:
            await client.arm(0, ArmMode[f"CUSTOM_{group}"])
        for partition in armed:
            await client.disarm(partition)

    async def put_zone_bypass(self, session_id: str, zone_id: int, value: bool) -> None:
        await self._coordinator.client.set_zone_bypass(zone_id - self._coordinator.zone_shift, value)


class LocalCoordinator(BentelAbsolutaCoordinator):
    """Keeps one connection open and publishes every change as it is seen."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry) -> None:
        super().__init__(hass, entry, LocalApi(self))  # type: ignore[arg-type]
        # Only refreshes the time of the last read: changes are pushed.
        self.update_interval = timedelta(seconds=60)
        self.client = AbsolutaClient(
            entry.data[CONF_HOST], self.pin, int(entry.data.get(CONF_PORT, DEFAULT_LOCAL_PORT))
        )
        self.zone_shift = _DEFAULT_SHIFT
        self.partition_shift = _DEFAULT_SHIFT
        self._groups: list[str] = []
        self._history_read = False
        # The panel does not say which mode it was armed with: remember it.
        self._modes_store = modes_store(hass, entry.entry_id)
        self._saved_modes: dict[str, Any] | None = None

    async def async_setup(self) -> None:
        self.client.on_auth_failed = lambda: self.entry.async_start_reauth(self.hass)
        self.entry.async_on_unload(self.client.stop)
        self.entry.async_on_unload(
            self.hass.bus.async_listen_once(EVENT_HOMEASSISTANT_STOP, self._async_stop)
        )
        self.entry.async_on_unload(self.client.add_event_listener(self._on_log))
        self.client.load_arming_snapshot(await self._modes_store.async_load())
        try:
            await self.client.start()
        except AuthenticationFailed as err:
            raise ConfigEntryAuthFailed("The panel rejected the PIN") from err
        except ITv2Error as err:
            raise ConfigEntryNotReady(str(err)) from err
        self._match_known_devices()
        self.entry.async_on_unload(self.client.add_listener(self._on_change))

    async def _async_stop(self, _event: Any) -> None:
        await self.client.stop()

    def _match_known_devices(self) -> None:
        """Give every zone the number it already had, whatever the cloud used.

        A wrong number would put a sensor in another one's place on the plan, so
        it is taken from the names instead of being assumed."""
        known: dict[str, dict[int, str]] = {"zone": {}, "partition": {}}
        for device in dr.async_entries_for_config_entry(
            dr.async_get(self.hass), self.entry.entry_id
        ):
            for identifier in device.identifiers:
                parts = identifier[1].rsplit(":", 2)
                if len(parts) == 3 and parts[1] in known and parts[2].isdecimal():
                    known[parts[1]][int(parts[2])] = (device.name or "").strip()
        self.zone_shift = self._shift(known["zone"], self.client.zone_labels)
        self.partition_shift = self._shift(known["partition"], self.client.partition_labels)

        serial = f"{self.serial}:group:"
        self._groups = sorted(
            entity.unique_id.removeprefix(serial)
            for entity in er.async_entries_for_config_entry(
                er.async_get(self.hass), self.entry.entry_id
            )
            if entity.unique_id.startswith(serial)
        )

    def _shift(self, known: dict[int, str], labels: dict[int, str]) -> int:
        votes = Counter(
            shift
            for number, label in labels.items()
            for shift in (-1, 0)
            if label.strip() and known.get(number + shift) == label.strip()
        )
        if known and not votes:
            self.logger.warning(
                "None of the names read from the panel match the known ones: "
                "check that this is the same panel"
            )
        return max((-1, 0), key=lambda shift: votes[shift])

    # ---- what the panel says, in the shape every entity reads ----

    def partitions_in_group(self, group: str) -> list[int]:
        mode = f"custom_{group.lower()}"
        return [
            p
            for p in self.client.user_partitions
            # A mode may arm only some partitions, though the order names them all.
            if p in self.client.partitions
            and self._arming(p) != ARMING_DISARM
            and (current := self.client.arming_mode(p))
            and current[0] == mode
        ]

    def _arming(self, partition: int) -> int:
        status = self.client.partitions[partition]
        if not status.armed:
            return ARMING_AWAY if partition in self.client.exit_delay else ARMING_DISARM
        mode = self.client.arming_mode(partition)
        if mode and mode[0] == "instant_stay":
            return ARMING_NO_DELAY
        return ARMING_STAY if status.stay and not status.away else ARMING_AWAY

    def _zone_state(self, zone: int) -> int:
        status = self.client.zones[zone]
        if status.alarm:
            return ZONE_STATUS_ALARM
        if status.bypassed:
            return ZONE_STATUS_BYPASSED
        return ZONE_STATUS_OPEN if status.open else ZONE_STATUS_OK

    def _partition_state(self, partition: int) -> int:
        status = self.client.partitions[partition]
        if status.alarm:
            return ZONE_STATUS_ALARM
        zones = self.client.partition_zones.get(partition, [])
        is_open = any(
            z in self.client.zones and self._zone_state(z) == ZONE_STATUS_OPEN for z in zones
        )
        return ZONE_STATUS_OPEN if status.not_ready or is_open else ZONE_STATUS_OK

    def _read(self) -> dict[str, Any]:
        client = self.client
        partitions = [p for p in client.user_partitions if p in client.partitions]
        zones = [z for z in client.user_zones if z in client.zones]
        arming = [self._arming(p) for p in partitions]
        warnings = sum(state == "trouble" for state in client.active_troubles.values()) + sum(
            s.tamper or s.fault or s.low_battery for s in (client.zones[z] for z in zones)
        )
        return {
            "main": {
                # Only "armed" when all of it is: half armed is not a safe house.
                "globalArmingStatus": all(arming) if arming else None,
                "alarmNum": sum(client.partitions[p].alarm for p in partitions),
                "warningNum": warnings,
                "installerRemoteAccess": None,
                "armingLabels": {g: client.arming_mode_labels.get(g, g) for g in self._groups},
                "armingStatus": {g: bool(self.partitions_in_group(g)) for g in self._groups},
            },
            "settings": {},
            "scenario": {},
            "alarm": {},
            "status": {
                "partitionIds": [p + self.partition_shift for p in partitions],
                "partitionLabels": [
                    client.partition_labels.get(p, f"Partition {p}").strip() for p in partitions
                ],
                "partitionStatus": [self._partition_state(p) for p in partitions],
                "armingStatus": arming,
                "zones": [
                    {
                        "zoneIds": [z + self.zone_shift for z in zones],
                        "zoneLabels": [
                            client.zone_labels.get(z, f"Zone {z}").strip() for z in zones
                        ],
                        "zoneStatus": [self._zone_state(z) for z in zones],
                        "zoneBypass": [client.zones[z].bypassed for z in zones],
                        "zoneBypassable": [True] * len(zones),
                    }
                ],
            },
        }

    async def _async_update_data(self) -> dict[str, Any]:
        if not self.client.connected:
            raise UpdateFailed("Not connected to the panel")
        data = self._read()
        if not data["status"]["partitionIds"]:
            raise UpdateFailed("The panel has not given its state yet")
        self.last_read = dt_util.utcnow()
        return data

    @callback
    def _on_change(self) -> None:
        if not self.client.connected:
            self.async_set_update_error(UpdateFailed("Connection to the panel lost"))
            return
        data = self._read()
        if not data["status"]["partitionIds"]:
            return
        self._save_modes()
        # The client reports every read, changed or not. Publishing them all
        # would fill the recorder with a new "last read" every few seconds.
        now = dt_util.utcnow()
        due = self.last_read is None or now - self.last_read >= _LAST_READ_EVERY
        if self._read_history() or due or data != self.data or not self.last_update_success:
            if due:
                self.last_read = now
            self.async_set_updated_data(data)

    def _save_modes(self) -> None:
        snapshot = self.client.arming_snapshot()
        if snapshot != self._saved_modes:
            self._saved_modes = snapshot
            self._modes_store.async_delay_save(lambda: snapshot, 1)

    # ---- the panel's log, as the same events the cloud gives ----

    @callback
    def _on_log(self, event_type: str, event: dict[str, Any]) -> None:
        if event_type != "log" or self._is_noise(int(event["event_id"], 16)):
            return
        notification = self._notification(
            int(event["event_id"], 16),
            event["text_en"],
            event["partitions"],
            event["zone"],
            event["timestamp"],
        )
        if self._history_read:
            self.recent_events = [describe_event(notification), *self.recent_events][
                :_RECENT_EVENTS
            ]
        self.hass.bus.async_fire(
            f"{DOMAIN}_event",
            {
                "serial": self.serial,
                "text": notification["text"],
                "event_type": notification["eventType"],
                "partition_text": notification["partitionText"],
                "who_text": notification["whoText"],
                "event_time": notification["eventTime"],
            },
        )
        async_dispatcher_send(self.hass, self.event_signal, describe_event(notification))

    @staticmethod
    def _is_noise(code: int) -> bool:
        """Phone calls, receipts and clock changes: the panel logs them by the dozen."""
        return code in _REQUESTS or any((code >> 12, code & 0x07FF) in IGNORABLE_EVENTS[name] for name in _NOISE)

    def _notification(
        self, code: int, text: str, areas: Sequence[int], zone: int | None, when: str | None
    ) -> dict[str, Any]:
        """A log entry, written like a cloud notification."""
        is_alarm = code >> 12 == 1 and not code & 0x0800
        kind = _EVENT_ALARM if is_alarm else _LOG_KINDS.get(code)
        language = "es" if self.hass.config.language.startswith("es") else "en"
        everywhere = len(areas) > 1 and set(areas) >= set(self.client.user_partitions)
        names = [self.client.partition_labels.get(p, f"Partition {p}").strip() for p in areas]
        if language == "es":
            text = _OTHER_TEXTS_ES.get(code, text)
        return {
            "text": text if kind is None else _TEXTS[language][kind],
            # Never a number the cloud already gives another meaning to.
            "eventType": code + 1000 if kind is None else kind,
            "partitionText": None if everywhere or not areas else ", ".join(names),
            "whoText": self.client.zone_labels.get(zone, f"Zone {zone}").strip() if zone else None,
            "eventTime": when,
        }

    def _read_history(self) -> bool:
        """Show what happened before Home Assistant started, without announcing it."""
        if self._history_read or not self.client.last_events:
            return False
        self._history_read = True
        self.recent_events = [
            describe_event(
                self._notification(
                    e.event_id,
                    e.text(False),
                    e.partitions,
                    e.zone,
                    e.timestamp.isoformat() if e.timestamp else None,
                )
            )
            for e in self.client.last_events
            if not self._is_noise(e.event_id)
        ]
        return True

    # ---- commands ----

    async def async_run_command(self, action: Command) -> None:
        if not self.client.connected:
            raise self._error("panel_busy")
        try:
            await action(self.api, "")
        except PartiallyArmed as err:
            names = [self.client.partition_labels.get(p, str(p)).strip() for p in err.not_armed]
            raise self._error("partly_armed", partitions=", ".join(names)) from err
        except CommandFailed as err:
            open_zones = [
                self.client.zone_labels.get(z, str(z)).strip() for z in self.client.open_zones()
            ]
            if open_zones:
                raise self._error("refused_open_zones", zones=", ".join(open_zones)) from err
            raise self._error("command_refused") from err
        except (ITv2Error, TimeoutError) as err:
            raise self._error("command_failed") from err

    def _error(self, key: str, **placeholders: str) -> HomeAssistantError:
        return HomeAssistantError(
            translation_domain=DOMAIN, translation_key=key, translation_placeholders=placeholders
        )

    async def async_clear_alarm_memory(self) -> None:
        """Ask the panel to forget past alarms, as its keypad does."""
        client = self.client
        if any(p.alarm for p in client.partitions.values()) or any(
            z.alarm for z in client.zones.values()
        ):
            raise self._error("alarm_in_progress")

        async def clear(_api: Any, _session: str) -> None:
            await client.user_activity(UserActivity.CLEAR_ALARM_MEMORY)

        await self.async_run_command(clear)

    async def async_read_now(self) -> None:
        if not self.client.connected:
            raise self._error("panel_busy")
        self.client.request_refresh()

    # ---- live view: this connection always is ----

    @property
    def live(self) -> bool:
        return self.client.connected

    @property
    def live_connected(self) -> bool:
        return self.client.connected

    async def async_start_live(self) -> None:
        """Nothing to do: changes already arrive as they happen."""

    async def async_stop_live(self) -> None:
        self.async_update_listeners()


async def async_check(host: str, port: int, pin: str) -> None:
    """Log in once, as the config flow's validation. Reads nothing, changes nothing."""
    client = AbsolutaClient(host, pin, port, load_labels=False)
    try:
        await client.connect(discover=False)
    finally:
        await client.disconnect()

