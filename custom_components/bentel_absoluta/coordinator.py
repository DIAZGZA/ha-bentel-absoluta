"""Two-tier data-update coordinator.

- Tier 1 (`notification/synchronize`, session-independent, cheap): polled
  every tick at `update_interval`. Drives HA event-bus notifications and
  triggers an opportunistic Tier 2 refresh when something new is seen.
- Tier 2 (a real session, opened on-demand): the *only* source of the
  structured per-zone/per-partition data every entity needs - opened at
  most every `snapshot_interval`, held only long enough to read the
  initial page burst, then closed immediately.

Tier 1 also applies a best-effort "fast path": on a new arm/disarm/alarm
notification, it optimistically updates the relevant partition's (or the
global) state immediately, rather than waiting for the next Tier 2
refresh. This is provisional by design - Tier 2 always overwrites it with
the authoritative value regardless, so a wrong guess self-corrects rather
than sticking. One real ambiguity exists: `eventType 255`'s own text
(written in whatever language the panel itself is configured for, not
necessarily Home Assistant's) cannot distinguish Stay from No Delay when
it reads as a partial arm, since a plain synchronize entry carries no
armingStatus enum value, just human text - see PARTIAL_ARM_TEXT_MARKERS
in const.py. That's resolved by defaulting to Stay (the more common
real-world case) for that one text - not by skipping the fast path, since
"armed" is correct either way and only the specific sub-mode shown could
be briefly wrong, exactly the kind of provisional gap Tier 2 already
exists to correct.
"""

from __future__ import annotations

import asyncio
import logging
import time
from collections.abc import Awaitable, Callable
from datetime import datetime, timedelta
from typing import Any

from aiohttp import ClientError
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.dispatcher import async_dispatcher_send
from homeassistant.helpers.storage import Store
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed
from homeassistant.util import dt as dt_util

from .api import (
    BentelAbsolutaApiClient,
    BentelAbsolutaAuthError,
    BentelAbsolutaBusyError,
    BentelAbsolutaConnectionError,
    BentelAbsolutaError,
)
from .const import (
    ARMING_AWAY,
    ARMING_DISARM,
    ARMING_STAY,
    COMMAND_CONFIRM_TIMEOUT,
    COMMAND_SETTLE_TIME,
    CONF_PIN,
    CONF_SERIAL,
    CONF_SNAPSHOT_INTERVAL,
    CONF_SYNC_INTERVAL,
    DEFAULT_SNAPSHOT_INTERVAL,
    DEFAULT_SYNC_INTERVAL,
    DISARM_TEXT_MARKERS,
    DOMAIN,
    LIVE_DURATION,
    LIVE_MAX_FAILURES,
    LIVE_RETRY_DELAY,
    PARTIAL_ARM_TEXT_MARKERS,
    SESSION_CEILING_COMMAND,
    SESSION_CEILING_SNAPSHOT,
    TIER1_FAILURE_THRESHOLD,
    TIER2_FAILURE_THRESHOLD,
    ZONE_STATUS_ALARM,
)

# notification/synchronize eventType values.
_EVENT_ARMED = 255
_EVENT_ACCESS = 3
_EVENT_DISARMED = 254
_EVENT_ALARM = 0

_LOGGER = logging.getLogger(__name__)

_REQUIRED_PAGES = {"main", "settings", "status", "scenario"}
_STORE_VERSION = 1
_RECENT_EVENTS = 20

# Returns False if there was nothing to send.
type Command = Callable[[BentelAbsolutaApiClient, str], Awaitable[bool | None]]


def event_kind(notification: dict[str, Any]) -> str:
    """Our own name for a `notification/synchronize` entry."""
    event_type = notification.get("eventType")
    if event_type == _EVENT_ARMED:
        return "armed"
    if event_type == _EVENT_DISARMED:
        return "disarmed"
    if event_type == _EVENT_ACCESS:
        text = f"{notification.get('text')} {notification.get('eventTypeText')}".lower()
        return "disarmed" if any(m in text for m in DISARM_TEXT_MARKERS) else "access"
    return "alarm" if event_type == _EVENT_ALARM else "other"


def describe_event(notification: dict[str, Any]) -> dict[str, Any]:
    """The readable part of a notification."""
    return {
        "kind": event_kind(notification),
        "text": notification.get("text") or notification.get("eventTypeText"),
        "partition": (notification.get("partitionText") or "").strip("() ") or None,
        "who": (notification.get("whoText") or "").strip() or None,
        "time": notification.get("eventTime"),
    }


def _is_partial_arm_text(event_type_text: str) -> bool:
    """Whether a `notification/synchronize` "armed" entry's own text
    reads as a partial/Stay arm rather than a full/Away arm - see
    PARTIAL_ARM_TEXT_MARKERS for how to extend this to another panel
    language."""
    lowered = event_type_text.lower()
    return any(marker in lowered for marker in PARTIAL_ARM_TEXT_MARKERS)


def sync_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    """Remembers the last notification already seen."""
    return Store(hass, _STORE_VERSION, f"{DOMAIN}_{entry_id}_sync")


def cleared_store(hass: HomeAssistant, entry_id: str) -> Store[dict[str, Any]]:
    """Remembers the notifications removed from the list."""
    return Store(hass, _STORE_VERSION, f"{DOMAIN}_{entry_id}_cleared", private=True)


class BentelAbsolutaCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """Coordinator holding the merged main/settings/status/scenario/alarm
    page data, refreshed per the two-tier design above."""

    def __init__(self, hass: HomeAssistant, entry: ConfigEntry, api: BentelAbsolutaApiClient) -> None:
        sync_interval = entry.options.get(CONF_SYNC_INTERVAL, DEFAULT_SYNC_INTERVAL)
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=sync_interval),
            config_entry=entry,
        )
        self.entry = entry
        self.api = api
        self.serial: str = entry.data[CONF_SERIAL]
        self.pin: str = entry.data[CONF_PIN]

        self._session_lock = asyncio.Lock()
        self._tier1_failures = 0
        self._tier2_failures = 0
        # None = a full read is pending. Never 0.0: time.monotonic() counts
        # from the machine's boot, so 0.0 looks recent on a fresh boot.
        self._last_tier2_time: float | None = None
        self.last_read: datetime | None = None
        self.panel_device_id: str | None = None
        self._live_until: float | None = None
        self._live_task: asyncio.Task[None] | None = None
        self.recent_events: list[dict[str, Any]] = []
        self._cleared: list[dict[str, Any]] = []
        self._cleared_store = cleared_store(hass, entry.entry_id)
        self._store = sync_store(hass, entry.entry_id)
        self._last_synchronize_id = 0
        self._synchronize_baseline_set = False

        self.data: dict[str, Any] = {
            "main": {},
            "settings": {},
            "status": {},
            "scenario": {},
            "alarm": {},
        }

    @property
    def event_signal(self) -> str:
        """Dispatcher signal with each new panel notification."""
        return f"{DOMAIN}_{self.entry.entry_id}_event"

    async def async_load_cleared(self) -> None:
        self._cleared = (await self._cleared_store.async_load() or {}).get("events", [])

    @property
    def shown_events(self) -> list[dict[str, Any]]:
        """The recent notifications, newest first, up to the last ones cleared."""
        for position, event in enumerate(self.recent_events):
            if event in self._cleared:
                return self.recent_events[:position]
        return self.recent_events

    async def async_clear_events(self) -> None:
        """Empty the list shown here. The panel keeps its own log."""
        if not self.recent_events:
            return
        self._cleared = list(self.recent_events)
        await self._cleared_store.async_save({"events": self._cleared})
        self.async_update_listeners()

    @property
    def tier1_failures(self) -> int:
        return self._tier1_failures

    @property
    def tier2_failures(self) -> int:
        return self._tier2_failures

    @property
    def snapshot_interval(self) -> float:
        return self.entry.options.get(CONF_SNAPSHOT_INTERVAL, DEFAULT_SNAPSHOT_INTERVAL)

    async def async_setup(self) -> None:
        """Register push once at startup - session-independent, safe to
        leave registered indefinitely."""
        last = await self._store.async_load()
        # `synchronize` returns a *full* history, not a delta - on a
        # brand-new install there's no persisted last_id yet, so the very
        # first Tier 1 poll must only
        # establish a baseline (highest id seen so far) rather than
        # treating the entire historical backlog as "new" and firing a
        # storm of HA events / fast-path guesses for old history.
        self._synchronize_baseline_set = last is not None
        if last:
            self._last_synchronize_id = last.get("last_id", 0)
        _LOGGER.debug(
            "Coordinator setup: sync_interval=%ss snapshot_interval=%ss last_synchronize_id=%s (baseline_set=%s)",
            self.update_interval.total_seconds() if self.update_interval else None,
            self.snapshot_interval,
            self._last_synchronize_id,
            self._synchronize_baseline_set,
        )
        try:
            result = await self.api.register_push_panels([self.serial])
            _LOGGER.debug("notification/panels registration at startup: %s", result)
        except BentelAbsolutaError:
            _LOGGER.debug("notification/panels registration failed at startup", exc_info=True)

    def _merge_page(self, page_name: str | None, page_data: dict[str, Any]) -> None:
        if not page_name:
            return
        page = self.data.setdefault(page_name, {})
        old, new = page.get("zones"), page_data.get("zones")
        if old and new and len(old) == len(new):
            # A diff may carry only the fields that changed in each group.
            page_data = {
                **page_data,
                "zones": [{**a, **b} for a, b in zip(old, new, strict=True)],
            }
        page.update(page_data)

    async def _async_update_data(self) -> dict[str, Any]:
        new_event_seen = await self._poll_tier1()

        if new_event_seen:
            # Stays pending until a read succeeds, even if this one fails.
            self._last_tier2_time = None
        if self.live_connected:
            # The open session already delivers every change.
            pass
        elif (
            self._last_tier2_time is None
            or time.monotonic() - self._last_tier2_time >= self.snapshot_interval
        ):
            await self._run_tier2()

        if self.last_read is None:
            # Nothing is known about the panel yet. Failing here makes Home
            # Assistant retry the setup instead of showing a made-up state.
            raise UpdateFailed("The panel could not be read yet")

        if self._tier1_failures >= TIER1_FAILURE_THRESHOLD or self._tier2_failures >= TIER2_FAILURE_THRESHOLD:
            raise UpdateFailed(
                f"tier1_failures={self._tier1_failures} tier2_failures={self._tier2_failures}"
            )
        return self.data

    # ---- Tier 1: notification/synchronize ----

    async def _poll_tier1(self) -> bool:
        """Returns True if something new may have changed the panel."""
        try:
            notifications = await self.api.synchronize()
        except BentelAbsolutaError:
            self._tier1_failures += 1
            _LOGGER.debug("Tier 1 poll failed (%s consecutive)", self._tier1_failures, exc_info=True)
            return False

        if self._tier1_failures:
            _LOGGER.info("Tier 1 poll recovered after %s consecutive failures", self._tier1_failures)
        self._tier1_failures = 0
        _LOGGER.debug("Tier 1 poll: %d notification(s) in backlog", len(notifications))

        newest = sorted(notifications, key=lambda n: n.get("id", 0), reverse=True)
        self.recent_events = [describe_event(n) for n in newest[:_RECENT_EVENTS]]

        if not self._synchronize_baseline_set:
            # First-ever poll for this config entry: `synchronize` is a
            # full history, not a delta, so treat every entry already in
            # it as "already seen" rather than firing events/fast-path
            # guesses for old history - only genuinely new activity from
            # here on should do that.
            if notifications:
                self._last_synchronize_id = max(n.get("id", 0) for n in notifications)
                await self._store.async_save({"last_id": self._last_synchronize_id})
            self._synchronize_baseline_set = True
            _LOGGER.debug("Tier 1: seeded synchronize baseline at id=%s", self._last_synchronize_id)
            return False

        new_ids = [n for n in notifications if n.get("id", 0) > self._last_synchronize_id]
        if not new_ids:
            return False

        _LOGGER.debug("Tier 1: %d new notification(s) since id=%s", len(new_ids), self._last_synchronize_id)
        new_ids.sort(key=lambda n: n.get("id", 0))
        for notification in new_ids:
            self.hass.bus.async_fire(
                f"{DOMAIN}_event",
                {
                    "serial": self.serial,
                    "text": notification.get("text"),
                    "event_type": notification.get("eventType"),
                    "partition_text": notification.get("partitionText"),
                    "who_text": notification.get("whoText"),
                    "event_time": notification.get("eventTime"),
                },
            )
            async_dispatcher_send(
                self.hass, self.event_signal, describe_event(notification)
            )
            if not self.live_connected:
                self._apply_fast_path(notification)
        self._last_synchronize_id = new_ids[-1]["id"]
        await self._store.async_save({"last_id": self._last_synchronize_id})
        # Reading the panel is itself an access: reading again because of one
        # would never end, and would keep the panel's only connection busy.
        return any(event_kind(n) != "access" for n in new_ids)

    def _partition_index(self, partition_text: str | None) -> int | None:
        """Match a synchronize entry's `partitionText` (e.g. "(CONTACTOS
        )") against the last-known partitionLabels. Returns None both for
        a null/multi-partition partitionText (null means the event covers
        more than one partition) and for a label that doesn't match
        anything we know - callers treat both cases the same way (fall
        back to a global update), since guessing the wrong partition
        would be worse than not guessing at all."""
        if not partition_text:
            return None
        target = partition_text.strip("() ").strip()
        labels = self.data.get("status", {}).get("partitionLabels", [])
        for i, label in enumerate(labels):
            if label.strip() == target:
                return i
        return None

    def _mark_zone_alarm(self, zone_label: str) -> None:
        zone_label = zone_label.strip()
        for group in self.data.get("status", {}).get("zones", []):
            labels = group.get("zoneLabels", [])
            for i, label in enumerate(labels):
                if label.strip() == zone_label:
                    group["zoneStatus"][i] = ZONE_STATUS_ALARM

    def _apply_fast_path(self, notification: dict[str, Any]) -> None:
        """Best-effort, provisional entity-state update from one
        `notification/synchronize` entry - see the module docstring for
        why the Stay/No-Delay ambiguity doesn't block this. Every value
        touched here is unconditionally overwritten by the next Tier 2
        refresh, so a wrong guess self-corrects rather than sticking."""
        event_type = notification.get("eventType")
        status = self.data.setdefault("status", {})
        main = self.data.setdefault("main", {})
        arming_status = status.get("armingStatus")
        idx = self._partition_index(notification.get("partitionText"))

        if event_type == _EVENT_ARMED:
            # A partial-arm text is ambiguous between Stay and No Delay
            # (both produce the same text) - default to Stay, the more
            # common real-world case. Any other text is treated as
            # unambiguous - a full/Away arm.
            event_type_text = notification.get("eventTypeText") or ""
            mode = ARMING_STAY if _is_partial_arm_text(event_type_text) else ARMING_AWAY
            if idx is not None and arming_status is not None and idx < len(arming_status):
                arming_status[idx] = mode
            else:
                main["globalArmingStatus"] = True
        elif event_kind(notification) == "disarmed":
            if idx is not None and arming_status is not None and idx < len(arming_status):
                arming_status[idx] = ARMING_DISARM
            else:
                main["globalArmingStatus"] = False
        elif event_type == _EVENT_ALARM:
            main["alarmNum"] = main.get("alarmNum", 0) + 1
            who_text = (notification.get("whoText") or "").strip()
            if who_text:
                self._mark_zone_alarm(who_text)
            else:
                partition_status = status.get("partitionStatus")
                if idx is not None and partition_status is not None and idx < len(partition_status):
                    partition_status[idx] = ZONE_STATUS_ALARM

    # ---- Tier 2: on-demand session snapshot ----

    async def _run_tier2(self) -> None:
        _LOGGER.debug("Tier 2 refresh starting")
        try:
            await self._run_session()
        except BentelAbsolutaAuthError as err:
            _LOGGER.debug("Tier 2 refresh: wrong PIN, triggering reauth")
            raise ConfigEntryAuthFailed("Bentel Absoluta PIN rejected") from err
        except BentelAbsolutaError as err:
            self._tier2_failures += 1
            _LOGGER.debug(
                "Tier 2 refresh failed (%s consecutive): %s", self._tier2_failures, err, exc_info=True
            )
            return

        if self._tier2_failures:
            _LOGGER.info("Tier 2 refresh recovered after %s consecutive failures", self._tier2_failures)
        self._mark_read()
        _LOGGER.debug("Tier 2 refresh completed successfully")

    def _mark_read(self) -> None:
        self._tier2_failures = 0
        self._last_tier2_time = time.monotonic()
        self.last_read = dt_util.utcnow()

    async def async_run_command(self, action: Command) -> None:
        """Open a session, run `action` (an arm/disarm/bypass PUT), wait
        (best-effort) for its confirming diff, then close and publish the
        new state."""
        await self._async_user_session(action, SESSION_CEILING_COMMAND)

    async def async_read_now(self) -> None:
        """Full read requested by the user."""
        await self._async_user_session(None, SESSION_CEILING_SNAPSHOT)

    async def _async_user_session(self, action: Command | None, ceiling: float) -> None:
        """Run a session on behalf of the user, with readable errors."""
        # The panel takes one session at a time: the live one steps aside.
        await self._async_cancel_live_task()
        try:
            await self._async_user_session_alone(action, ceiling)
        finally:
            self._ensure_live()

    async def _async_user_session_alone(self, action: Command | None, ceiling: float) -> None:
        try:
            confirmed = await self._run_session(action, ceiling)
        except BentelAbsolutaError as err:
            # A command may have arrived even if its answer got lost.
            self._last_tier2_time = None
            if isinstance(err, BentelAbsolutaAuthError):
                self.entry.async_start_reauth(self.hass)
                key = "wrong_pin"
            elif isinstance(err, BentelAbsolutaBusyError):
                key = "panel_busy"
            else:
                key = "read_failed" if action is None else "command_failed"
            raise HomeAssistantError(translation_domain=DOMAIN, translation_key=key) from err

        self._mark_read()
        if not confirmed:
            # Sent, but the new state has not been seen: read it again.
            self._last_tier2_time = None
            await self.async_request_refresh()
            return
        self.async_set_updated_data(self.data)

    # ---- live view ----

    @property
    def live(self) -> bool:
        """Whether the live view is on."""
        return self._live_until is not None

    @property
    def live_connected(self) -> bool:
        return self._live_task is not None and not self._live_task.done()

    async def async_start_live(self) -> None:
        """Follow the panel in real time for LIVE_DURATION seconds."""
        self._live_until = time.monotonic() + LIVE_DURATION
        await self._async_cancel_live_task()
        self._ensure_live()
        self.async_update_listeners()

    async def async_stop_live(self) -> None:
        self._live_until = None
        await self._async_cancel_live_task()
        self.async_update_listeners()

    def _ensure_live(self) -> None:
        if self.live and not self.live_connected:
            self._live_task = self.entry.async_create_background_task(
                self.hass, self._async_live(), f"{DOMAIN} live view"
            )

    async def _async_cancel_live_task(self) -> None:
        task, self._live_task = self._live_task, None
        if task and not task.done():
            task.cancel()
            await asyncio.wait([task])

    async def _async_live(self) -> None:
        try:
            await self._async_live_sessions()
        except Exception:
            _LOGGER.exception("The live view stopped unexpectedly")
        # Never keep saying "live" once nobody is listening to the panel.
        self._live_until = None
        self._live_task = None
        self.async_update_listeners()

    async def _async_live_sessions(self) -> None:
        failures = 0
        while self._live_until is not None and time.monotonic() < self._live_until:
            before = self.last_read
            try:
                await self._run_session(live=True)
            except BentelAbsolutaAuthError:
                self.entry.async_start_reauth(self.hass)
                break
            except BentelAbsolutaError as err:
                # The server drops long sessions by itself: just reconnect.
                failures = 1 if self.last_read != before else failures + 1
                _LOGGER.debug("Live session ended (%s in a row): %s", failures, err)
                if failures >= LIVE_MAX_FAILURES:
                    break
                await asyncio.sleep(LIVE_RETRY_DELAY)

    async def _async_follow(self, session_id: str, tracking_id: str, cache_date: str) -> None:
        """Publish every change until the live view ends."""
        self._mark_read()
        self.async_set_updated_data(self.data)
        while True:
            events, tracking_id, cache_date = await self.api.poll(
                session_id, tracking_id, cache_date
            )
            for event in events:
                self._merge_page(event.page_name, event.page_data)
            if events:
                self._mark_read()
                self.async_set_updated_data(self.data)

    async def _run_session(
        self,
        action: Command | None = None,
        ceiling: float = SESSION_CEILING_SNAPSHOT,
        live: bool = False,
    ) -> bool:
        """The shared session lifecycle: open -> credentials -> wait for
        the initial burst (watching for a wrongPin deviceError first) ->
        optional command + best-effort confirm -> close. Wrapped in a
        lock so this integration never contends with *itself*, and in a
        hard ceiling independent of the per-step timeouts, so a bug in
        those can never turn into holding the exclusive session lock
        indefinitely.

        Returns False if a command was sent but its result was not seen."""
        sent = False
        confirmed = False
        following = False
        async with self._session_lock:
            try:
                async with asyncio.timeout(ceiling) as limit:
                    session_id = await self.api.create_session(self.serial)
                    try:
                        await self.api.submit_credentials(session_id, self.pin)

                        tracking_id, cache_date = "0", "0"
                        seen_pages: set[str] = set()
                        while not _REQUIRED_PAGES.issubset(seen_pages):
                            events, tracking_id, cache_date = await self.api.poll(
                                session_id, tracking_id, cache_date
                            )
                            for event in events:
                                self._merge_page(event.page_name, event.page_data)
                                if event.page_name:
                                    seen_pages.add(event.page_name)
                        _LOGGER.debug("Initial page burst complete: %s", seen_pages)

                        # Safe to call every session, not just the first ever -
                        # no observed downside once past the initial burst.
                        await self.api.put_settings_notifications(session_id)

                        if live and self._live_until is not None:
                            left = self._live_until - time.monotonic()
                            limit.reschedule(asyncio.get_running_loop().time() + max(left, 0))
                            following = True
                            await self._async_follow(session_id, tracking_id, cache_date)

                        if action is None or await action(self.api, session_id) is False:
                            return True
                        sent = True
                        async with asyncio.timeout(COMMAND_CONFIRM_TIMEOUT) as window:
                            while True:
                                events, tracking_id, cache_date = await self.api.poll(
                                    session_id, tracking_id, cache_date
                                )
                                for event in events:
                                    self._merge_page(event.page_name, event.page_data)
                                if events and not confirmed:
                                    confirmed = True
                                    window.reschedule(
                                        asyncio.get_running_loop().time() + COMMAND_SETTLE_TIME
                                    )
                    finally:
                        await self.api.delete_session(session_id)
            except (TimeoutError, ClientError, ValueError, KeyError, BentelAbsolutaError) as err:
                # Once the panel accepts a command it is fire-and-forget: not
                # seeing the confirmation is not a failure of the command.
                if sent:
                    _LOGGER.debug("Command sent, confirmed=%s (%r)", confirmed, err)
                    return confirmed
                if isinstance(err, BentelAbsolutaError):
                    raise
                if following and limit.expired():
                    return True
                # A dropped connection or an answer that makes no sense.
                raise BentelAbsolutaConnectionError(repr(err)) from err
        return confirmed
