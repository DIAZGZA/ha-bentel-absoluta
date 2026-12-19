"""The integration in a real Home Assistant, against a simulated panel."""

import asyncio
import copy
from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.exceptions import HomeAssistantError, ServiceValidationError
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

import custom_components.bentel_absoluta.coordinator as coordinator_module
from custom_components.bentel_absoluta.api import (
    BentelAbsolutaApiClient,
    BentelAbsolutaAuthError,
    BentelAbsolutaBusyError,
    BentelAbsolutaConnectionError,
    LongPollEvent,
)
from custom_components.bentel_absoluta.diagnostics import async_get_config_entry_diagnostics

DOMAIN = "bentel_absoluta"
SERIAL = "SERIAL0001"
PAGES = {
    "main": {
        "globalArmingStatus": True,
        "alarmNum": 0,
        "warningNum": 0,
        "installerRemoteAccess": False,
        "armingLabels": {"A": "Noche"},
        "armingStatus": {"A": False},
    },
    "settings": {"panel": f"id {SERIAL}"},
    "scenario": {},
    "status": {
        "partitionIds": [1, 2],
        "partitionLabels": ["Casa", "Garaje"],
        "partitionStatus": [0, 0],
        "armingStatus": [2, 2],
        "zones": [
            {
                "zoneIds": [7, 8],
                "zoneLabels": ["Puerta", "Ventana"],
                "zoneStatus": [0, 5],
                "zoneBypass": [False, False],
                "zoneBypassable": [True, True],
            }
        ],
    },
}


class Panel:
    """Stands in for BentelAbsolutaApiClient."""

    def __init__(self) -> None:
        self.pages = copy.deepcopy(PAGES)
        self.session_error: Exception | None = None
        self.confirm: str = "yes"
        self.notifications: list[dict] = []
        self.sent: list[tuple] = []
        self.opened = 0
        self.poll_error: Exception | None = None
        self.closed = 0
        self._pushed: list[LongPollEvent] = []
        self._pending: list[str] = []

    async def create_session(self, serial):
        if self.session_error:
            raise self.session_error
        self.opened += 1
        self._pending = list(self.pages)
        self._after_command = False
        return "session"

    async def submit_credentials(self, session_id, pin): ...

    async def delete_session(self, session_id):
        self.closed += 1

    async def put_settings_notifications(self, session_id): ...

    async def register_push_panels(self, panels, credentials=""):
        return {}

    async def synchronize(self, credentials=""):
        return self.notifications

    async def poll(self, session_id, tracking_id="0", cache_date="0"):
        if self._after_command and self.confirm == "lost":
            raise BentelAbsolutaConnectionError("connectionLost")
        while not self._pending and not self._after_command and not self._pushed:  # noqa: ASYNC110
            await asyncio.sleep(0.01)
            if self.poll_error:
                raise self.poll_error
        if self._pushed:
            return [self._pushed.pop()], "0", "0"
        if not self._pending or (self._after_command and self.confirm == "silent"):
            await asyncio.sleep(60)
        name = self._pending.pop(0)
        return [LongPollEvent("pageReady", name, copy.deepcopy(self.pages[name]))], "0", "0"

    def push(self, page, data):
        self._pushed.append(LongPollEvent("pageChanged", page, data))

    def _command(self, *what):
        self.sent.append(what)
        self._after_command = True
        self._pending = ["main", "status"]

    async def put_global_arming(self, session_id, value):
        self.pages["main"]["globalArmingStatus"] = value
        self.pages["status"]["armingStatus"] = [2, 2] if value else [0, 0]
        self._command("global", value)

    async def put_partition_arming(self, session_id, partition_id, mode):
        self.pages["status"]["armingStatus"][partition_id - 1] = mode
        self._command("partition", partition_id, mode)

    async def put_group_arming(self, session_id, group):
        status = self.pages["main"]["armingStatus"]
        status[group] = not status[group]
        self._command("group", group)

    async def put_zone_bypass(self, session_id, zone_id, value):
        self.pages["status"]["zones"][0]["zoneBypass"][zone_id - 7] = value
        self._command("bypass", zone_id, value)


@pytest.fixture(autouse=True)
def _fast(enable_custom_integrations):
    with (
        patch.object(coordinator_module, "COMMAND_CONFIRM_TIMEOUT", 0.2),
        patch.object(coordinator_module, "COMMAND_SETTLE_TIME", 0.05),
    ):
        yield


@pytest.fixture
def panel():
    fake = Panel()
    methods = [name for name in dir(Panel) if not name.startswith("_") and name != "push" and callable(getattr(Panel, name))]
    with patch.multiple(BentelAbsolutaApiClient, **{name: getattr(fake, name) for name in methods}):
        yield fake


async def add(hass, **options):
    assert await async_setup_component(hass, "http", {})
    entry = MockConfigEntry(
        domain=DOMAIN,
        unique_id=SERIAL,
        data={"name": "Piso", "serial": SERIAL, "pin": "SECRETPIN", "client_id": "CLIENT"},
        options=options,
    )
    entry.add_to_hass(hass)
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def eid(hass, platform, suffix):
    found = er.async_get(hass).async_get_entity_id(platform, DOMAIN, f"{SERIAL}:{suffix}")
    assert found, suffix
    return found


def state(hass, platform, suffix):
    return hass.states.get(eid(hass, platform, suffix)).state


async def call(hass, platform, service, suffix, **data):
    await hass.services.async_call(
        platform, service, {"entity_id": eid(hass, platform, suffix), **data}, blocking=True
    )
    await hass.async_block_till_done()


@pytest.mark.parametrize("uptime", [5, 60, 5000])
async def test_reads_the_panel_however_recent_the_boot_is(hass, panel, uptime):
    with patch.object(coordinator_module.time, "monotonic", lambda: uptime):
        entry = await add(hass)
    assert entry.state is ConfigEntryState.LOADED
    assert state(hass, "alarm_control_panel", "global") == "armed_away"
    assert state(hass, "alarm_control_panel", "partition:2:alarm") == "armed_away"
    assert state(hass, "binary_sensor", "zone:8:opening") == "on"
    assert hass.states.get(eid(hass, "sensor", "open_zones")).attributes["zones"] == ["Ventana"]


async def test_never_claims_disarmed_without_reading_the_panel(hass, panel):
    panel.session_error = BentelAbsolutaBusyError("BUSY")
    entry = await add(hass)
    assert entry.state is ConfigEntryState.SETUP_RETRY
    assert not hass.states.async_all("alarm_control_panel")

    panel.session_error = None
    await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert state(hass, "alarm_control_panel", "partition:1:alarm") == "armed_away"


async def test_command_shows_the_new_state_at_once(hass, panel):
    await add(hass)
    await call(hass, "alarm_control_panel", "alarm_disarm", "global")
    assert state(hass, "alarm_control_panel", "global") == "disarmed"
    assert state(hass, "alarm_control_panel", "partition:1:alarm") == "disarmed"
    await call(hass, "alarm_control_panel", "alarm_arm_home", "partition:1:alarm")
    assert state(hass, "alarm_control_panel", "partition:1:alarm") == "armed_home"


@pytest.mark.parametrize("confirm", ["lost", "silent"])
async def test_unconfirmed_command_is_read_again_not_an_error(hass, panel, confirm):
    await add(hass)
    panel.confirm = confirm
    await call(hass, "alarm_control_panel", "alarm_disarm", "global")
    assert state(hass, "alarm_control_panel", "global") == "disarmed"
    assert panel.closed == 3


async def test_errors_are_readable(hass, panel):
    entry = await add(hass)
    for error, key in (
        (BentelAbsolutaBusyError("BUSY"), "panel_busy"),
        (BentelAbsolutaConnectionError("x"), "command_failed"),
        (BentelAbsolutaAuthError("x"), "wrong_pin"),
    ):
        panel.session_error = error
        with pytest.raises(HomeAssistantError) as raised:
            await call(hass, "alarm_control_panel", "alarm_disarm", "global")
        assert raised.value.translation_key == key
    assert state(hass, "alarm_control_panel", "global") == "armed_away"
    assert any(entry.async_get_active_flows(hass, {"reauth"}))


async def test_optional_code(hass, panel):
    await add(hass, code="2468")
    for data in ({}, {"code": "1111"}):
        for suffix in ("global", "partition:1:alarm"):
            with pytest.raises(ServiceValidationError):
                await call(hass, "alarm_control_panel", "alarm_disarm", suffix, **data)
    with pytest.raises(ServiceValidationError):
        await call(hass, "switch", "turn_off", "group:A")
    assert not panel.sent
    await call(hass, "alarm_control_panel", "alarm_disarm", "global", code="2468")
    await call(hass, "alarm_control_panel", "alarm_arm_away", "global")
    assert panel.sent == [("global", False), ("global", True)]


async def test_optional_code_also_to_arm(hass, panel):
    await add(hass, code="2468", code_arm_required=True)
    with pytest.raises(ServiceValidationError):
        await call(hass, "alarm_control_panel", "alarm_arm_away", "global")
    with pytest.raises(ServiceValidationError):
        await call(hass, "alarm_control_panel", "alarm_arm_away", "global", code="1")
    assert not panel.sent


async def test_group_toggle_uses_the_state_just_read(hass, panel):
    await add(hass)
    # Someone switched it on from the app: "turn on" must not toggle it off.
    panel.pages["main"]["armingStatus"]["A"] = True
    await call(hass, "switch", "turn_on", "group:A")
    assert not panel.sent
    assert state(hass, "switch", "group:A") == "on"
    await call(hass, "switch", "turn_off", "group:A")
    assert panel.sent == [("group", "A")]


async def test_read_now_and_bypass(hass, panel):
    await add(hass)
    panel.pages["status"]["zones"][0]["zoneStatus"] = [5, 5]
    await call(hass, "button", "press", "read_now")
    assert state(hass, "sensor", "open_zones") == "2"
    await call(hass, "switch", "turn_on", "zone:7:bypass")
    assert state(hass, "switch", "zone:7:bypass") == "on"


async def test_cleared_notifications_stay_cleared(hass, panel):
    panel.notifications = [
        {"id": n, "eventType": 255, "eventTypeText": "Armado", "eventTime": f"t{n}"} for n in (1, 2)
    ]
    entry = await add(hass)
    event = eid(hass, "event", "events")

    def times():
        return [e["time"] for e in hass.states.get(event).attributes["recent"]]

    assert times() == ["t2", "t1"]
    await call(hass, "button", "press", "clear_events")
    assert times() == []
    await call(hass, "button", "press", "clear_events")
    panel.notifications.append({"id": 3, "eventType": 254, "eventTime": "t3"})
    await entry.runtime_data.coordinator.async_refresh()
    await hass.async_block_till_done()
    assert times() == ["t3"]
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert times() == ["t3"]
    # Only the panel itself can forget an alarm, and the cloud offers no way.
    assert not er.async_get(hass).async_get_entity_id(
        "button", DOMAIN, f"{SERIAL}:clear_alarm_memory"
    )


async def test_new_notifications_reach_the_event_entity(hass, panel):
    old = {"id": 1, "eventType": 255, "eventTypeText": "Armado", "eventTime": "t1"}
    panel.notifications = [old]
    entry = await add(hass)
    event = eid(hass, "event", "events")
    assert hass.states.get(event).state == "unknown"
    assert [e["kind"] for e in hass.states.get(event).attributes["recent"]] == ["armed"]

    panel.notifications = [
        old,
        {"id": 2, "eventType": 0, "text": "Alarma", "partitionText": "(Casa )", "whoText": "Puerta "},
    ]
    # The read that follows fails: it stays pending for the next cycle.
    panel.session_error = BentelAbsolutaBusyError("BUSY")
    coordinator = entry.runtime_data.coordinator
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    attributes = hass.states.get(event).attributes
    assert (attributes["event_type"], attributes["partition"], attributes["who"]) == (
        "alarm",
        "Casa",
        "Puerta",
    )
    assert state(hass, "alarm_control_panel", "global") == "triggered"
    panel.session_error = None
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert state(hass, "alarm_control_panel", "global") == "armed_away"


async def test_a_valid_code_is_not_a_disarm_and_does_not_read_again(hass, panel):
    """Every read is an access for the panel, and it notifies it."""
    code = {"eventType": 3, "text": " Cod. Valido - APP - Ana ", "whoText": "Ana"}
    panel.notifications = [{"id": 1, "eventType": 255, "text": "ARMADO Ana"}]
    entry = await add(hass)
    coordinator, event = entry.runtime_data.coordinator, eid(hass, "event", "events")
    before, seen = state(hass, "alarm_control_panel", "global"), coordinator.last_read
    assert before == "armed_away"
    panel.notifications = [*panel.notifications, {"id": 2, **code}]
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(event).attributes["event_type"] == "access"
    assert state(hass, "alarm_control_panel", "global") == before
    assert coordinator.last_read == seen

    panel.notifications = [*panel.notifications, {"id": 3, **code}, {"id": 4, "eventType": 254, "text": "DESARMADO Ana"}]
    await coordinator.async_refresh()
    await hass.async_block_till_done()
    assert hass.states.get(event).attributes["event_type"] == "disarmed"
    assert coordinator.last_read > seen


async def test_diagnostics_have_no_secrets(hass, panel):
    entry = await add(hass, code="2468")
    text = str(await async_get_config_entry_diagnostics(hass, entry))
    for secret in (SERIAL, "SECRETPIN", "CLIENT", "2468", "Piso"):
        assert secret not in text


async def test_config_options_and_reauth_flows(hass, panel):
    assert await async_setup_component(hass, "http", {})
    flow = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    result = await hass.config_entries.flow.async_configure(
        flow["flow_id"], {"name": "Piso", "serial": SERIAL, "pin": "0"}
    )
    assert result["type"] == "create_entry"
    await hass.async_block_till_done()
    entry = result["result"]

    async def options(step, values):
        flow = await hass.config_entries.options.async_init(entry.entry_id)
        assert flow["type"] == "menu"
        await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": step})
        result = await hass.config_entries.options.async_configure(flow["flow_id"], values)
        assert result["type"] == "create_entry"
        await hass.async_block_till_done()

    times = {"sync_interval": 30, "snapshot_interval": 300, "code_arm_required": False}
    await options("ajustes", {**times, "code": "2468"})
    with pytest.raises(ServiceValidationError):
        await call(hass, "alarm_control_panel", "alarm_disarm", "global")
    await options(
        "grabacion",
        {"enabled": False, "duration": 20, "lookback": 0, "local_dir": "/media/x", "keep_local": True, "cam_7": "camera.hall"},
    )
    assert entry.options["code"] == "2468"  # one section does not wipe another
    await options("ajustes", times)
    assert "code" not in entry.options
    assert entry.options["record"]["cameras"] == {"7": "camera.hall"}
    await call(hass, "alarm_control_panel", "alarm_disarm", "global")

    entry.async_start_reauth(hass)
    await hass.async_block_till_done()
    flow = hass.config_entries.flow.async_progress()[0]
    result = await hass.config_entries.flow.async_configure(flow["flow_id"], {"pin": "1"})
    assert result["reason"] == "reauth_successful"
    await hass.async_block_till_done()
    assert entry.data["pin"] == "1"
    assert entry.state is ConfigEntryState.LOADED


async def test_live_view_follows_the_panel(hass, panel):
    entry = await add(hass)
    await call(hass, "switch", "turn_on", "live")
    await asyncio.sleep(0.05)
    assert state(hass, "switch", "live") == "on"

    # A detector trips: only the changed fields arrive.
    panel.push("status", {"zones": [{"zoneStatus": [5, 0]}]})
    await asyncio.sleep(0.05)
    assert state(hass, "binary_sensor", "zone:7:opening") == "on"
    assert state(hass, "binary_sensor", "zone:8:opening") == "off"

    # The scheduled update must not wait for the open session...
    async with asyncio.timeout(1):
        await entry.runtime_data.coordinator.async_refresh()
        # ...and neither must a command, after which the live view goes on.
        await call(hass, "alarm_control_panel", "alarm_disarm", "global")
    assert state(hass, "alarm_control_panel", "global") == "disarmed"
    await asyncio.sleep(0.05)
    assert entry.runtime_data.coordinator.live_connected

    await call(hass, "switch", "turn_off", "live")
    assert state(hass, "switch", "live") == "off"
    assert panel.opened == panel.closed


async def test_live_view_ends_by_itself(hass, panel):
    entry = await add(hass)
    with patch.object(coordinator_module, "LIVE_DURATION", 0.1):
        await call(hass, "switch", "turn_on", "live")
    await asyncio.sleep(0.3)
    assert state(hass, "switch", "live") == "off"
    assert panel.opened == panel.closed

    with patch.object(coordinator_module, "LIVE_RETRY_DELAY", 0):
        panel.session_error = BentelAbsolutaBusyError("BUSY")
        await call(hass, "switch", "turn_on", "live")
        await asyncio.sleep(0.05)
    assert state(hass, "switch", "live") == "off"
    panel.session_error = None
    await call(hass, "switch", "turn_on", "live")
    await asyncio.sleep(0.05)
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()
    assert panel.opened == panel.closed


async def test_plan_is_private_and_removed_with_the_panel(
    hass, panel, hass_ws_client, hass_read_only_access_token, hass_storage
):
    entry = await add(hass)
    floors = [
        {
            "name": "Baja",
            "image": "data:image/png;base64,AAAA",
            "items": [
                {"id": "keypad", "x": 0.5, "y": 1},
                {"id": f"binary_sensor.{'x' * 200}", "x": 0, "y": 0},
            ],
        }
    ]
    admin = await hass_ws_client(hass)

    async def ask(client, kind, **data):
        await client.send_json_auto_id({"type": f"{DOMAIN}/plan/{kind}", "entry_id": entry.entry_id, **data})
        return await client.receive_json()

    assert (await ask(admin, "get"))["result"] == {"floors": []}
    assert (await ask(admin, "save", floors=floors))["success"]
    bad = [{**floors[0], "image": "https://example.com/x.png"}]
    assert not (await ask(admin, "save", floors=bad))["success"]

    reader = await hass_ws_client(hass, hass_read_only_access_token)
    assert (await ask(reader, "get"))["result"] == {"floors": floors}
    assert (await ask(reader, "save", floors=[]))["error"]["code"] == "unauthorized"

    assert f"{DOMAIN}_{entry.entry_id}_plan" in hass_storage
    await hass.config_entries.async_remove(entry.entry_id)
    assert not [key for key in hass_storage if entry.entry_id in key]


@pytest.mark.parametrize("error", [OSError("odd"), ValueError("odd"), BentelAbsolutaConnectionError("x")])
async def test_live_view_never_lies_after_a_failure(hass, panel, error):
    await add(hass)
    with patch.object(coordinator_module, "LIVE_RETRY_DELAY", 0):
        await call(hass, "switch", "turn_on", "live")
        await asyncio.sleep(0.05)
        panel.session_error = error
        panel.poll_error = error
        await asyncio.sleep(0.1)
    assert state(hass, "switch", "live") == "off"
    assert panel.opened == panel.closed


async def test_new_zones_and_partitions_appear_without_reloading(hass, panel):
    entry = await add(hass)
    registry = er.async_get(hass)
    assert not registry.async_get_entity_id("binary_sensor", DOMAIN, f"{SERIAL}:zone:0:opening")
    status = panel.pages["status"]
    status["partitionIds"] = [1, 2, 0]
    status["partitionLabels"].append("Exterior")
    status["partitionStatus"].append(0)
    status["armingStatus"].append(0)
    status["zones"].append(
        {
            # Real panels number from 0, and some zones cannot be bypassed.
            "zoneIds": [0, 9],
            "zoneLabels": ["Porche", "Humo"],
            "zoneStatus": [5, 0],
            "zoneBypass": [False, False],
            "zoneBypassable": [True, False],
        }
    )
    await call(hass, "button", "press", "read_now")
    await hass.async_block_till_done()

    assert state(hass, "binary_sensor", "zone:0:opening") == "on"
    assert state(hass, "binary_sensor", "zone:9:alarm") == "off"
    assert state(hass, "switch", "zone:0:bypass") == "off"
    assert not registry.async_get_entity_id("switch", DOMAIN, f"{SERIAL}:zone:9:bypass")
    assert state(hass, "alarm_control_panel", "partition:0:alarm") == "disarmed"

    # Nothing is created twice, and nothing is left listening after unloading.
    total = len(hass.states.async_all())
    await call(hass, "button", "press", "read_now")
    await hass.async_block_till_done()
    assert len(hass.states.async_all()) == total
    assert await hass.config_entries.async_unload(entry.entry_id)


async def test_alexa_calls_once_per_alarm(hass, panel):
    from pytest_homeassistant_custom_component.common import async_mock_service

    entry = await add(hass)
    registry = er.async_get(hass)
    button = lambda: registry.async_get_entity_id("button", DOMAIN, f"{SERIAL}:test_alexa")
    assert button() is None
    said = async_mock_service(hass, "media_player", "play_media")

    async def options(values):
        flow = await hass.config_entries.options.async_init(entry.entry_id)
        await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "alexa"})
        result = await hass.config_entries.options.async_configure(flow["flow_id"], values)
        await hass.async_block_till_done()
        return result

    echo = registry.async_get_or_create("media_player", "alexa_media", "1", suggested_object_id="echo").entity_id
    assert (await options({"enabled": True, "entity_id": echo}))["errors"] == {"base": "alexa_incomplete"}
    await options({"enabled": True, "entity_id": echo, "command": " llama a Ana "})

    with pytest.raises(HomeAssistantError) as error:  # the Echo is off
        await call(hass, "button", "press", "test_alexa")
    assert error.value.translation_key == "alexa_unavailable" and not said
    hass.states.async_set(echo, "idle")
    await call(hass, "button", "press", "test_alexa")
    assert said.pop().data == {
        "entity_id": echo, "media_content_type": "custom", "media_content_id": "llama a Ana"}

    coordinator = entry.runtime_data.coordinator

    async def zones(first, second):
        data = copy.deepcopy(coordinator.data)
        data["status"]["zones"][0]["zoneStatus"] = [first, second]
        coordinator.async_set_updated_data(data)
        await hass.async_block_till_done()

    await zones(5, 0)  # only open
    assert not said
    await zones(1, 0)
    await zones(1, 1)  # a second detector of the same alarm
    await zones(0, 1)
    assert len(said) == 1
    await zones(0, 0)
    entry.runtime_data.alexa._last -= 200
    await zones(1, 0)
    assert len(said) == 2

    # The official integration takes the phrase another way.
    typed = async_mock_service(hass, "alexa_devices", "send_text_command")
    with patch("custom_components.bentel_absoluta.alexa.er.async_get") as fake:
        fake.return_value.async_get.return_value.platform = "alexa_devices"
        fake.return_value.async_get.return_value.device_id = "abc"
        await entry.runtime_data.alexa.async_call()
    assert typed[0].data == {"device_id": "abc", "text_command": "llama a Ana"}

    await options({"enabled": False})  # emptied: the button goes away
    assert button() is None


async def test_voice_number_is_checked_and_served_to_the_card(hass, panel, hass_ws_client):
    entry = await add(hass)
    client = await hass_ws_client(hass)

    async def options(values):
        flow = await hass.config_entries.options.async_init(entry.entry_id)
        await hass.config_entries.options.async_configure(flow["flow_id"], {"next_step_id": "voz"})
        result = await hass.config_entries.options.async_configure(flow["flow_id"], values)
        await hass.async_block_till_done()
        return result

    async def served(entry_id=entry.entry_id):
        await client.send_json_auto_id({"type": f"{DOMAIN}/voice/get", "entry_id": entry_id})
        return await client.receive_json()

    assert (await served())["result"] == {"mode": "", "number": ""}
    assert not (await served("other"))["success"]
    for mode, number in (("ha", ""), ("ha", "250@pbx"), ("sip", "javascript:alert(1)"), ("tel", "+")):
        assert (await options({"mode": mode, "number": number}))["errors"] == {"base": "voice_number"}
    await options({"mode": "ha", "number": " 2 50 "})
    assert (await served())["result"] == {"mode": "ha", "number": "250"}
    await options({"mode": "sip", "number": "250@pbx.local:5060"})
    assert (await served())["result"]["number"] == "250@pbx.local:5060"
    await options({"mode": "no"})
    assert (await served())["result"] == {"mode": "", "number": ""}
