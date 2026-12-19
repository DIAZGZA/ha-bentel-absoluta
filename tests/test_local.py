"""The local connection, in a real Home Assistant, against a simulated ABS-IP."""

import asyncio
from unittest.mock import patch

import pytest
from homeassistant.config_entries import ConfigEntryState
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.setup import async_setup_component
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.bentel_absoluta.diagnostics import async_get_config_entry_diagnostics
from custom_components.bentel_absoluta.itv2.const import Cmd

from .fake_panel import FakePanel

DOMAIN = "bentel_absoluta"
SERIAL = "SERIAL0001"


@pytest.fixture(autouse=True)
def _custom(enable_custom_integrations, socket_enabled): ...


@pytest.fixture
async def panel():
    fake = FakePanel(zones=(1, 2, 3))
    await fake.start()
    yield fake
    await fake.stop()
    assert fake.errors == []


def entry_for(panel, **data):
    return MockConfigEntry(
        domain=DOMAIN,
        unique_id=SERIAL,
        data={
            "name": "Piso",
            "serial": SERIAL,
            "pin": "1234",
            "client_id": "CLIENT",
            "host": "127.0.0.1",
            "port": panel.port,
            **data,
        },
    )


async def start(hass, entry, devices=None):
    assert await async_setup_component(hass, "http", {})
    entry.add_to_hass(hass)
    for key, name in (devices or {}).items():
        dr.async_get(hass).async_get_or_create(
            config_entry_id=entry.entry_id, identifiers={(DOMAIN, f"{SERIAL}:{key}")}, name=name
        )
    await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def eid(hass, platform, suffix):
    found = er.async_get(hass).async_get_entity_id(platform, DOMAIN, f"{SERIAL}:{suffix}")
    assert found, suffix
    return found


def state(hass, platform, suffix):
    return hass.states.get(eid(hass, platform, suffix)).state


async def until(hass, check):
    async with asyncio.timeout(8):
        while not check():
            await asyncio.sleep(0.05)
            await hass.async_block_till_done()


async def call(hass, platform, service, suffix):
    await hass.services.async_call(
        platform, service, {"entity_id": eid(hass, platform, suffix)}, blocking=True
    )


async def stop(hass, entry):
    assert await hass.config_entries.async_unload(entry.entry_id)
    await hass.async_block_till_done()


async def test_arms_disarms_and_follows_the_zones(hass, panel):
    entry = await start(hass, entry_for(panel))
    assert entry.state is ConfigEntryState.LOADED
    assert state(hass, "alarm_control_panel", "global") == "disarmed"

    panel.zone_raw[2] = 1
    entry.runtime_data.coordinator.client.request_refresh()
    await until(hass, lambda: state(hass, "binary_sensor", "zone:1:opening") == "on")
    assert state(hass, "binary_sensor", "zone:0:opening") == "off"
    panel.zone_raw[2] = 0
    entry.runtime_data.coordinator.client.request_refresh()
    await until(hass, lambda: state(hass, "binary_sensor", "zone:1:opening") == "off")

    await call(hass, "alarm_control_panel", "alarm_arm_away", "partition:0:alarm")
    await until(hass, lambda: state(hass, "alarm_control_panel", "partition:0:alarm") == "armed_away")
    assert state(hass, "alarm_control_panel", "partition:1:alarm") == "disarmed"
    assert state(hass, "alarm_control_panel", "global") == "disarmed"  # only half of it

    await call(hass, "alarm_control_panel", "alarm_arm_away", "global")
    await until(hass, lambda: state(hass, "alarm_control_panel", "global") == "armed_away")
    await call(hass, "alarm_control_panel", "alarm_disarm", "global")
    await until(hass, lambda: state(hass, "alarm_control_panel", "global") == "disarmed")
    assert panel.part_raw[1][0] == panel.part_raw[2][0] == 2
    await stop(hass, entry)


@pytest.mark.parametrize("first", [0, 1])
async def test_every_sensor_keeps_its_number(hass, panel, first):
    """The plan hangs from these numbers: they must not move by one."""
    known = {f"zone:{n + first}": f"Zona {n + 1:02d}" for n in range(3)}
    entry = await start(hass, entry_for(panel), known)
    names = {
        identifier[1].removeprefix(f"{SERIAL}:"): device.name
        for device in dr.async_entries_for_config_entry(dr.async_get(hass), entry.entry_id)
        for identifier in device.identifiers
    }
    zones = {key: name for key, name in names.items() if key.startswith("zone:")}
    assert zones == known
    await stop(hass, entry)


async def test_events_look_like_the_cloud_ones(hass, panel):
    entry = await start(hass, entry_for(panel))
    client = entry.runtime_data.coordinator.client
    await until(hass, lambda: client._events_initialized)
    seen = []
    hass.bus.async_listen("bentel_absoluta_event", lambda e: seen.append(e.data))
    for record in (
        {"event_id": 0x004D, "parts": (1, 2)},
        {"event_id": 0x0078},  # "SMS sent": noise
        {"event_id": 0x1007, "who": 1, "parts": (2,)},
        {"event_id": 0x0066, "parts": (1,)},
    ):
        panel.log_event(**record)
    await client.check_events()
    await hass.async_block_till_done()
    assert [(e["event_type"], e["partition_text"], e["who_text"]) for e in seen] == [
        (255, None, None),
        (0, "Area 03", "Zona 02"),
        (254, "Area 02", None),
    ]
    recent = hass.states.get(eid(hass, "event", "events")).attributes["recent"]
    assert [e["kind"] for e in recent[:3]] == ["disarmed", "alarm", "armed"]
    await stop(hass, entry)


async def test_clears_the_alarm_memory_but_never_during_an_alarm(hass, panel):
    entry = await start(hass, entry_for(panel))
    orders = lambda: [p[-1] for cmd, p in panel.log if cmd == Cmd.USER_ACTIVITY and p[-1] != 4]  # noqa: E731
    panel.part_raw[1][:] = b"\x05\x01\x00"
    panel.push_partition_status()
    await until(hass, lambda: state(hass, "alarm_control_panel", "global") == "triggered")
    with pytest.raises(HomeAssistantError) as error:
        await call(hass, "button", "press", "clear_alarm_memory")
    assert error.value.translation_key == "alarm_in_progress" and not orders()
    panel.part_raw[1][:] = b"\x02\x00\x00"
    panel.push_partition_status()
    await until(hass, lambda: state(hass, "alarm_control_panel", "global") == "disarmed")
    await call(hass, "button", "press", "clear_alarm_memory")
    assert orders() == [8]
    await stop(hass, entry)


async def test_says_which_zone_prevents_arming(hass, panel):
    panel.zone_raw[1] = 1
    entry = await start(hass, entry_for(panel))
    with pytest.raises(HomeAssistantError) as error:
        await call(hass, "alarm_control_panel", "alarm_arm_away", "partition:0:alarm")
    assert error.value.translation_key == "refused_open_zones"
    assert error.value.translation_placeholders == {"zones": "Zona 01"}
    assert state(hass, "alarm_control_panel", "partition:0:alarm") == "disarmed"
    await stop(hass, entry)


async def test_an_alarm_is_seen_and_a_lost_panel_is_unavailable(hass, panel):
    entry = await start(hass, entry_for(panel))
    panel.part_raw[1][:] = b"\x05\x01\x00"
    panel.push_partition_status()
    await until(hass, lambda: state(hass, "alarm_control_panel", "global") == "triggered")
    assert state(hass, "binary_sensor", "alarm_active") == "on"

    panel.writer.close()
    await until(hass, lambda: state(hass, "alarm_control_panel", "global") == "unavailable")
    with pytest.raises(HomeAssistantError):
        await call(hass, "button", "press", "read_now")
    await stop(hass, entry)


async def test_wrong_pin_asks_for_it_and_diagnostics_hide_the_address(hass, panel):
    entry = await start(hass, entry_for(panel))
    report = str(await async_get_config_entry_diagnostics(hass, entry))
    assert "127.0.0.1" not in report and "1234" not in report and SERIAL not in report
    await stop(hass, entry)
    hass.config_entries.async_update_entry(entry, data={**entry.data, "pin": "9999"})
    await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_ERROR
    assert [f["context"]["source"] for f in hass.config_entries.flow.async_progress()] == ["reauth"]


async def test_switches_between_the_cloud_and_the_network(hass, panel):
    entry = entry_for(panel)
    await start(hass, entry)
    before = {e.unique_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)}

    async def reconfigure(**data):
        flow = await entry.start_reconfigure_flow(hass)
        result = await hass.config_entries.flow.async_configure(flow["flow_id"], data)
        await hass.async_block_till_done()
        return result

    # A wrong port changes nothing, and the running connection comes back.
    result = await reconfigure(host="127.0.0.1", port=1)
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "cannot_connect_local"}
    assert entry.state is ConfigEntryState.LOADED and entry.data["port"] == panel.port

    result = await reconfigure(host=" 127.0.0.1 ", port=panel.port)
    assert result["reason"] == "reconfigure_successful"
    assert entry.state is ConfigEntryState.LOADED and entry.data["host"] == "127.0.0.1"
    after = {e.unique_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id)}
    assert before == after

    with patch("custom_components.bentel_absoluta.BentelAbsolutaCoordinator") as cloud:
        cloud.side_effect = RuntimeError("cloud")
        await reconfigure(port=panel.port)
        assert cloud.called and not entry.data["host"]


async def test_armed_with_every_zone_open_and_bypassed(hass, panel):
    """As seen on a real Absoluta 48: one partition holding the zones of the others."""
    hass.config.language = "es"
    panel.zone_raw.update({1: 0x81, 2: 0x81, 3: 0x81})
    panel.part_raw[1][0] = panel.part_raw[2][0] = 5
    entry = await start(hass, entry_for(panel))
    assert state(hass, "alarm_control_panel", "global") == "armed_away"
    assert state(hass, "switch", "zone:0:bypass") == "on"
    assert state(hass, "binary_sensor", "zone:0:opening") == "off"
    client = entry.runtime_data.coordinator.client
    await until(hass, lambda: client._events_initialized)
    seen = []
    hass.bus.async_listen("bentel_absoluta_event", lambda e: seen.append(e.data["text"]))
    panel.log_event(0x0013, where=11, parts=range(1, 9))
    await client.check_events()
    await hass.async_block_till_done()
    assert seen == ["Código no válido"]
    await stop(hass, entry)


async def test_a_mode_that_arms_only_some_partitions(hass, panel):
    entry = entry_for(panel)
    entry.add_to_hass(hass)
    for group in "AB":
        er.async_get(hass).async_get_or_create(
            "switch", DOMAIN, f"{SERIAL}:group:{group}", config_entry=entry
        )
    await start(hass, entry)
    assert state(hass, "switch", "group:B") == "off"

    await call(hass, "switch", "turn_on", "group:B")
    await until(hass, lambda: state(hass, "switch", "group:B") == "on")
    assert state(hass, "switch", "group:A") == "off"
    assert state(hass, "alarm_control_panel", "partition:0:alarm") == "disarmed"
    assert state(hass, "alarm_control_panel", "partition:1:alarm").startswith("armed")

    # The panel forgets to say the mode after a restart: it has to be remembered.
    client = entry.runtime_data.coordinator.client
    await until(hass, lambda: client._events_initialized)
    await asyncio.sleep(1.2)
    await hass.config_entries.async_reload(entry.entry_id)
    await until(hass, lambda: state(hass, "switch", "group:B") == "on")

    await call(hass, "switch", "turn_off", "group:B")
    await until(hass, lambda: state(hass, "switch", "group:B") == "off")
    assert panel.part_raw[2][0] == 2
    await stop(hass, entry)


async def test_unchanged_reads_do_not_fill_the_history(hass, panel):
    hass.config.language = "es"
    panel.log_event(0x4000)
    entry = await start(hass, entry_for(panel))
    coordinator = entry.runtime_data.coordinator
    client = coordinator.client
    await until(hass, lambda: client._events_initialized and coordinator.recent_events)
    published = []
    entry.async_on_unload(coordinator.async_add_listener(lambda: published.append(1)))
    for _ in range(5):
        await client.refresh()
        client._notify()
    assert not published
    panel.zone_raw[1] = 1
    client.request_refresh()
    await until(hass, lambda: state(hass, "binary_sensor", "zone:0:opening") == "on")

    seen = []
    hass.bus.async_listen("bentel_absoluta_event", lambda e: seen.append(e.data["text"]))
    for code in (0x0069, 0x0044, 0x4802):
        panel.log_event(code)
    await client.check_events()
    await hass.async_block_till_done()
    assert seen == ["Armado rechazado", "Zona reactivada"]
    await stop(hass, entry)
