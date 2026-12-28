"""Config Flow for Bentel Absoluta.

Validation runs the exact same session-lifecycle sequence the
coordinator's Tier 2 refresh does (session -> credentials -> wait for
the burst, watching for a
wrongPin deviceError -> settings/notifications -> close) rather than a
lighter-weight check - this is deliberate, not extra work, since it's the
one real proof the serial+PIN pair actually works and it seeds
`enabledNotifications` for the newly-generated clientId at the same time.
"""

from __future__ import annotations

import asyncio
import logging
import re
from typing import Any

import voluptuous as vol
from aiohttp import ClientError
from homeassistant.config_entries import (
    ConfigEntry,
    ConfigEntryState,
    ConfigFlow,
    ConfigFlowResult,
    OptionsFlowWithReload,
)
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.selector import (
    BooleanSelector,
    EntitySelector,
    EntitySelectorConfig,
    NumberSelector,
    NumberSelectorConfig,
    NumberSelectorMode,
    SelectSelector,
    SelectSelectorConfig,
    TextSelector,
    TextSelectorConfig,
    TextSelectorType,
)

from .api import (
    BentelAbsolutaApiClient,
    BentelAbsolutaAuthError,
    BentelAbsolutaBusyError,
    BentelAbsolutaConnectionError,
    generate_client_id,
)
from .bridge import BridgeAuthError, BridgeError, async_check_bridge
from .const import (
    ALEXA_COMMAND,
    ALEXA_ENABLED,
    ALEXA_ENTITY,
    CONF_ALEXA,
    CONF_BRIDGE_TOKEN,
    CONF_BRIDGE_URL,
    CONF_CLIENT_ID,
    CONF_CODE,
    CONF_CODE_ARM,
    CONF_NAME,
    CONF_PIN,
    CONF_RECORD,
    CONF_SERIAL,
    CONF_SNAPSHOT_INTERVAL,
    CONF_SYNC_INTERVAL,
    CONF_VOICE,
    DEFAULT_FTP_PORT,
    DEFAULT_LOCAL_PORT,
    DEFAULT_RECORD_DURATION,
    DEFAULT_RECORD_LOCAL_DIR,
    DEFAULT_RECORD_LOOKBACK,
    DEFAULT_SFTP_PORT,
    DEFAULT_SMTP_PORT,
    DEFAULT_SNAPSHOT_INTERVAL,
    DEFAULT_SYNC_INTERVAL,
    DOMAIN,
    MIN_SNAPSHOT_INTERVAL,
    RECORD_CAMERAS,
    RECORD_DURATION,
    RECORD_EMAIL,
    RECORD_ENABLED,
    RECORD_FTP,
    RECORD_KEEP_LOCAL,
    RECORD_LOCAL_DIR,
    RECORD_LOOKBACK,
    RECORD_SFTP,
    RECORD_SMB,
    SESSION_CEILING_SNAPSHOT,
    UNREACHABLE_RETRY_DELAY,
    VOICE_MODE,
    VOICE_NUMBER,
)
from .entity import all_zone_ids
from .itv2.client import AuthenticationFailed, ITv2Error
from .local import async_check
from .voz import MODES, valid

_LOGGER = logging.getLogger(__name__)

_REQUIRED_PAGES = {"main", "settings", "status", "scenario"}

_USER_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_NAME): TextSelector(TextSelectorConfig(type=TextSelectorType.TEXT)),
        vol.Required(CONF_SERIAL): TextSelector(TextSelectorConfig(type=TextSelectorType.TEXT)),
        vol.Required(CONF_PIN): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
    }
)
_REAUTH_SCHEMA = vol.Schema(
    {vol.Required(CONF_PIN): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))}
)


class CannotConnect(HomeAssistantError):
    """Network/timeout, or the panel is busy (another client holds the session)."""


class InvalidAuth(HomeAssistantError):
    """Wrong serial (409 UNREACHABLE, persisting across a retry) or wrong PIN (wrongPin)."""


async def _check_local(host: str, port: int, pin: str) -> None:
    """Log in through the home network, without reading or changing anything."""
    try:
        await async_check(host, port, pin)
    except (AuthenticationFailed, ValueError) as err:
        # ValueError: the panel only takes PINs of 1 to 6 digits.
        raise InvalidAuth from err
    except (ITv2Error, TimeoutError) as err:
        raise CannotConnect from err


async def _bootstrap(hass: HomeAssistant, serial: str, pin: str, client_id: str) -> None:
    """Run the full session lifecycle once, as Config Flow validation.

    Raises CannotConnect / InvalidAuth, with an UNREACHABLE retry-once
    rule (see below) since that error code alone can't distinguish a
    wrong serial from a transiently-unreachable real panel.
    """
    session = async_get_clientsession(hass)
    api = BentelAbsolutaApiClient(session, client_id)

    session_id: str | None = None
    for attempt in range(2):
        try:
            session_id = await api.create_session(serial)
            break
        except BentelAbsolutaBusyError as err:
            if str(err) == "BUSY":
                # A real client already holds the session - not an auth
                # problem, and retrying won't help within Config Flow.
                raise CannotConnect from err
            # UNREACHABLE can also mean "wrong serial", but it's ambiguous
            # with a transient post-eviction blip - retry once before
            # concluding invalid_auth.
            if attempt == 0:
                await asyncio.sleep(UNREACHABLE_RETRY_DELAY)
                continue
            raise InvalidAuth from err
        except BentelAbsolutaConnectionError as err:
            raise CannotConnect from err

    assert session_id is not None
    try:
        async with asyncio.timeout(SESSION_CEILING_SNAPSHOT):
            await api.submit_credentials(session_id, pin)

            tracking_id, cache_date = "0", "0"
            seen_pages: set[str] = set()
            while not _REQUIRED_PAGES.issubset(seen_pages):
                events, tracking_id, cache_date = await api.poll(session_id, tracking_id, cache_date)
                for event in events:
                    if event.page_name:
                        seen_pages.add(event.page_name)

            await api.put_settings_notifications(session_id)
            await api.register_push_panels([serial])
    except BentelAbsolutaAuthError as err:
        raise InvalidAuth from err
    except (BentelAbsolutaConnectionError, ClientError, TimeoutError) as err:
        raise CannotConnect from err
    finally:
        await api.delete_session(session_id)


class BentelAbsolutaConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Bentel Absoluta."""

    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Pick how to reach the panel: the home network, the add-on bridge, or the cloud."""
        return self.async_show_menu(step_id="user", menu_options=["cloud", "local", "bridge"])

    async def async_step_cloud(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The cloud: serial + PIN, validated against Absoluta's own servers."""
        errors: dict[str, str] = {}
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_SERIAL])
            self._abort_if_unique_id_configured()

            client_id = generate_client_id()
            try:
                await _bootstrap(self.hass, user_input[CONF_SERIAL], user_input[CONF_PIN], client_id)
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except Exception:  # noqa: BLE001 - fallback bucket, logged
                _LOGGER.exception("Unexpected exception during Bentel Absoluta setup")
                errors["base"] = "unknown"
            else:
                return self.async_create_entry(
                    title=user_input[CONF_NAME],
                    data={
                        CONF_NAME: user_input[CONF_NAME],
                        CONF_SERIAL: user_input[CONF_SERIAL],
                        CONF_PIN: user_input[CONF_PIN],
                        CONF_CLIENT_ID: client_id,
                    },
                )

        return self.async_show_form(step_id="cloud", data_schema=_USER_SCHEMA, errors=errors)

    async def async_step_local(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The home network: the panel's own ABS-IP module (ITv2, port 3064)."""
        errors: dict[str, str] = {}
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_SERIAL])
            self._abort_if_unique_id_configured()
            host = user_input[CONF_HOST].strip()
            port = int(user_input[CONF_PORT])
            try:
                await _check_local(host, port, user_input[CONF_PIN])
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected exception during Bentel Absoluta local setup")
                errors["base"] = "unknown"
            else:
                return self.async_create_entry(
                    title=user_input[CONF_NAME],
                    data={
                        CONF_NAME: user_input[CONF_NAME],
                        CONF_SERIAL: user_input[CONF_SERIAL],
                        CONF_PIN: user_input[CONF_PIN],
                        CONF_HOST: host,
                        CONF_PORT: port,
                    },
                )

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME): TextSelector(TextSelectorConfig(type=TextSelectorType.TEXT)),
                vol.Required(CONF_SERIAL): TextSelector(TextSelectorConfig(type=TextSelectorType.TEXT)),
                vol.Required(CONF_PIN): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
                vol.Required(CONF_HOST): TextSelector(),
                vol.Required(CONF_PORT, default=DEFAULT_LOCAL_PORT): NumberSelector(
                    NumberSelectorConfig(min=1, max=65535, mode=NumberSelectorMode.BOX)
                ),
            }
        )
        return self.async_show_form(step_id="local", data_schema=schema, errors=errors)

    async def async_step_bridge(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """The add-on bridge: share the BOSS ABS Install session, no PIN needed.

        The add-on is found by itself; the URL is only asked for as an override.
        """
        errors: dict[str, str] = {}
        if user_input is not None:
            await self.async_set_unique_id(user_input[CONF_SERIAL])
            self._abort_if_unique_id_configured()
            url = user_input.get(CONF_BRIDGE_URL, "").strip()
            session = async_get_clientsession(self.hass)
            try:
                await async_check_bridge(session, url, user_input[CONF_BRIDGE_TOKEN])
            except BridgeAuthError:
                errors["base"] = "invalid_auth"
            except BridgeError:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected exception during Bentel Absoluta bridge setup")
                errors["base"] = "unknown"
            else:
                data = {
                    CONF_NAME: user_input[CONF_NAME],
                    CONF_SERIAL: user_input[CONF_SERIAL],
                    CONF_PIN: "",
                    CONF_BRIDGE_TOKEN: user_input[CONF_BRIDGE_TOKEN],
                }
                if url:
                    data[CONF_BRIDGE_URL] = url
                return self.async_create_entry(title=user_input[CONF_NAME], data=data)

        schema = vol.Schema(
            {
                vol.Required(CONF_NAME): TextSelector(TextSelectorConfig(type=TextSelectorType.TEXT)),
                vol.Required(CONF_SERIAL): TextSelector(TextSelectorConfig(type=TextSelectorType.TEXT)),
                vol.Required(CONF_BRIDGE_TOKEN): TextSelector(
                    TextSelectorConfig(type=TextSelectorType.PASSWORD)
                ),
                vol.Optional(CONF_BRIDGE_URL): TextSelector(),
            }
        )
        return self.async_show_form(step_id="bridge", data_schema=schema, errors=errors)

    async def async_step_reauth(self, entry_data: dict[str, Any]) -> ConfigFlowResult:
        return await self.async_step_reauth_confirm()

    async def async_step_reauth_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reauth_entry()
        if user_input is not None:
            try:
                if entry.data.get(CONF_HOST):
                    await _check_local(
                        entry.data[CONF_HOST], entry.data[CONF_PORT], user_input[CONF_PIN]
                    )
                else:
                    await _bootstrap(
                        self.hass,
                        entry.data[CONF_SERIAL],
                        user_input[CONF_PIN],
                        entry.data[CONF_CLIENT_ID],
                    )
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected exception during Bentel Absoluta reauth")
                errors["base"] = "unknown"
            else:
                return self.async_update_reload_and_abort(
                    entry, data_updates={CONF_PIN: user_input[CONF_PIN]}
                )

        return self.async_show_form(step_id="reauth_confirm", data_schema=_REAUTH_SCHEMA, errors=errors)

    async def async_step_reconfigure(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        """Switch between the cloud, the home network and the add-on bridge,
        keeping every entity, the floor plan and the options."""
        return self.async_show_menu(
            step_id="reconfigure", menu_options=["reconfigure_cloud", "reconfigure_local", "reconfigure_bridge"]
        )

    async def async_step_reconfigure_cloud(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            client_id = entry.data.get(CONF_CLIENT_ID) or generate_client_id()
            try:
                await _bootstrap(self.hass, entry.data[CONF_SERIAL], user_input[CONF_PIN], client_id)
            except CannotConnect:
                errors["base"] = "cannot_connect"
            except InvalidAuth:
                errors["base"] = "invalid_auth"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected exception during Bentel Absoluta reconfiguration")
                errors["base"] = "unknown"
            else:
                return self.async_update_reload_and_abort(
                    entry,
                    data={
                        CONF_NAME: entry.data[CONF_NAME],
                        CONF_SERIAL: entry.data[CONF_SERIAL],
                        CONF_PIN: user_input[CONF_PIN],
                        CONF_CLIENT_ID: client_id,
                    },
                )
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_PIN, description={"suggested_value": entry.data.get(CONF_PIN) or None}
                ): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))
            }
        )
        return self.async_show_form(step_id="reconfigure_cloud", data_schema=schema, errors=errors)

    async def async_step_reconfigure_local(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            host = user_input[CONF_HOST].strip()
            port = int(user_input[CONF_PORT])
            # The panel takes one connection, and this entry may be using it.
            running = entry.state is ConfigEntryState.LOADED
            if running:
                await self.hass.config_entries.async_unload(entry.entry_id)
            try:
                await _check_local(host, port, user_input[CONF_PIN])
            except CannotConnect:
                errors["base"] = "cannot_connect_local"
            except InvalidAuth:
                errors["base"] = "invalid_pin_local"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected exception during Bentel Absoluta reconfiguration")
                errors["base"] = "unknown"
            else:
                return self.async_update_reload_and_abort(
                    entry,
                    data={
                        CONF_NAME: entry.data[CONF_NAME],
                        CONF_SERIAL: entry.data[CONF_SERIAL],
                        CONF_PIN: user_input[CONF_PIN],
                        CONF_HOST: host,
                        CONF_PORT: port,
                    },
                )
            if running:
                await self.hass.config_entries.async_setup(entry.entry_id)
        schema = vol.Schema(
            {
                vol.Required(CONF_HOST, default=entry.data.get(CONF_HOST, "")): TextSelector(),
                vol.Required(
                    CONF_PORT, default=entry.data.get(CONF_PORT, DEFAULT_LOCAL_PORT)
                ): NumberSelector(NumberSelectorConfig(min=1, max=65535, mode=NumberSelectorMode.BOX)),
                vol.Required(
                    CONF_PIN, description={"suggested_value": entry.data.get(CONF_PIN) or None}
                ): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
            }
        )
        return self.async_show_form(step_id="reconfigure_local", data_schema=schema, errors=errors)

    async def async_step_reconfigure_bridge(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        entry = self._get_reconfigure_entry()
        if user_input is not None:
            url = user_input.get(CONF_BRIDGE_URL, "").strip()
            session = async_get_clientsession(self.hass)
            try:
                await async_check_bridge(session, url, user_input[CONF_BRIDGE_TOKEN])
            except BridgeAuthError:
                errors["base"] = "invalid_auth"
            except BridgeError:
                errors["base"] = "cannot_connect"
            except Exception:  # noqa: BLE001
                _LOGGER.exception("Unexpected exception during Bentel Absoluta reconfiguration")
                errors["base"] = "unknown"
            else:
                data = {
                    CONF_NAME: entry.data[CONF_NAME],
                    CONF_SERIAL: entry.data[CONF_SERIAL],
                    CONF_PIN: "",
                    CONF_BRIDGE_TOKEN: user_input[CONF_BRIDGE_TOKEN],
                }
                if url:
                    data[CONF_BRIDGE_URL] = url
                # Release the panel's session if this entry is holding it.
                if entry.state is ConfigEntryState.LOADED:
                    await self.hass.config_entries.async_unload(entry.entry_id)
                return self.async_update_reload_and_abort(entry, data=data)
        schema = vol.Schema(
            {
                vol.Required(
                    CONF_BRIDGE_TOKEN,
                    description={"suggested_value": entry.data.get(CONF_BRIDGE_TOKEN) or None},
                ): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
                vol.Optional(
                    CONF_BRIDGE_URL, description={"suggested_value": entry.data.get(CONF_BRIDGE_URL) or None}
                ): TextSelector(),
            }
        )
        return self.async_show_form(step_id="reconfigure_bridge", data_schema=schema, errors=errors)

    @staticmethod
    def async_get_options_flow(config_entry: ConfigEntry) -> BentelAbsolutaOptionsFlow:
        return BentelAbsolutaOptionsFlow()


class BentelAbsolutaOptionsFlow(OptionsFlowWithReload):
    """Options: the poll intervals + code, plus recording a camera on alarm.

    A menu splits the three unrelated concerns so each form stays short.
    Every step merges its own keys into the existing options and leaves the
    rest untouched, so saving one section never wipes another.
    """

    def _merge(self, updated: dict[str, Any]) -> ConfigFlowResult:
        """Save `updated` on top of whatever options already exist."""
        return self.async_create_entry(data={**self.config_entry.options, **updated})

    def _record(self) -> dict[str, Any]:
        return dict(self.config_entry.options.get(CONF_RECORD) or {})

    def _zones(self) -> dict[int, str]:
        """zoneId -> label from the running coordinator (empty if not loaded)."""
        data = getattr(getattr(self.config_entry, "runtime_data", None), "coordinator", None)
        return all_zone_ids(data.data) if data and data.data else {}

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_show_menu(step_id="init", menu_options=["ajustes", "grabacion", "destinos", "voz", "alexa"])

    async def async_step_ajustes(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            if user_input[CONF_SNAPSHOT_INTERVAL] < MIN_SNAPSHOT_INTERVAL:
                errors["base"] = "snapshot_interval_too_low"
            else:
                # An emptied code is not sent at all: it has to be removed here.
                kept = {k: v for k, v in self.config_entry.options.items() if k != CONF_CODE}
                return self.async_create_entry(data={**kept, **user_input})

        current_sync = self.config_entry.options.get(CONF_SYNC_INTERVAL, DEFAULT_SYNC_INTERVAL)
        current_snapshot = self.config_entry.options.get(CONF_SNAPSHOT_INTERVAL, DEFAULT_SNAPSHOT_INTERVAL)
        schema = vol.Schema(
            {
                vol.Required(CONF_SYNC_INTERVAL, default=current_sync): NumberSelector(
                    NumberSelectorConfig(min=10, max=3600, unit_of_measurement="s")
                ),
                vol.Required(CONF_SNAPSHOT_INTERVAL, default=current_snapshot): NumberSelector(
                    NumberSelectorConfig(min=MIN_SNAPSHOT_INTERVAL, max=86400, unit_of_measurement="s")
                ),
                vol.Optional(
                    CONF_CODE,
                    description={"suggested_value": self.config_entry.options.get(CONF_CODE)},
                ): TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD)),
                vol.Required(
                    CONF_CODE_ARM, default=self.config_entry.options.get(CONF_CODE_ARM, False)
                ): BooleanSelector(),
            }
        )
        return self.async_show_form(step_id="ajustes", data_schema=schema, errors=errors)

    async def async_step_grabacion(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Turn recording on and map one camera to each zone."""
        record = self._record()
        zones = self._zones()
        if user_input is not None:
            cameras = {
                str(zone_id): user_input[f"cam_{zone_id}"]
                for zone_id in zones
                if user_input.get(f"cam_{zone_id}")
            }
            record.update(
                {
                    RECORD_ENABLED: user_input[RECORD_ENABLED],
                    RECORD_DURATION: int(user_input[RECORD_DURATION]),
                    RECORD_LOOKBACK: int(user_input[RECORD_LOOKBACK]),
                    RECORD_LOCAL_DIR: user_input[RECORD_LOCAL_DIR].strip(),
                    RECORD_KEEP_LOCAL: user_input[RECORD_KEEP_LOCAL],
                    RECORD_CAMERAS: cameras,
                }
            )
            return self._merge({CONF_RECORD: record})

        mapping = record.get(RECORD_CAMERAS) or {}
        schema: dict[Any, Any] = {
            vol.Required(RECORD_ENABLED, default=record.get(RECORD_ENABLED, False)): BooleanSelector(),
            vol.Required(
                RECORD_DURATION, default=record.get(RECORD_DURATION, DEFAULT_RECORD_DURATION)
            ): NumberSelector(NumberSelectorConfig(min=1, max=300, unit_of_measurement="s")),
            vol.Required(
                RECORD_LOOKBACK, default=record.get(RECORD_LOOKBACK, DEFAULT_RECORD_LOOKBACK)
            ): NumberSelector(NumberSelectorConfig(min=0, max=60, unit_of_measurement="s")),
            vol.Required(
                RECORD_LOCAL_DIR, default=record.get(RECORD_LOCAL_DIR, DEFAULT_RECORD_LOCAL_DIR)
            ): TextSelector(),
            vol.Required(RECORD_KEEP_LOCAL, default=record.get(RECORD_KEEP_LOCAL, True)): BooleanSelector(),
        }
        for zone_id, _label in zones.items():
            schema[
                vol.Optional(
                    f"cam_{zone_id}",
                    description={"suggested_value": mapping.get(str(zone_id))},
                )
            ] = EntitySelector(EntitySelectorConfig(domain="camera"))

        legend = (
            "\n".join(f"- `cam_{zone_id}` → {label}" for zone_id, label in zones.items())
            if zones
            else "No zones have been read from the panel yet."
        )
        return self.async_show_form(
            step_id="grabacion",
            data_schema=vol.Schema(schema),
            description_placeholders={"zonas": legend},
        )

    async def async_step_voz(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Which number the card calls to talk to the house."""
        errors: dict[str, str] = {}
        values = dict(self.config_entry.options.get(CONF_VOICE) or {})
        if user_input is not None:
            number = re.sub(r"\s", "", user_input.get(VOICE_NUMBER, ""))
            values = {VOICE_MODE: user_input[VOICE_MODE], VOICE_NUMBER: number}
            if values[VOICE_MODE] == "no" or valid(values[VOICE_MODE], number):
                return self._merge({CONF_VOICE: {} if values[VOICE_MODE] == "no" else values})
            errors["base"] = "voice_number"
        schema = vol.Schema(
            {
                vol.Required(VOICE_MODE, default=values.get(VOICE_MODE, "no")): SelectSelector(
                    SelectSelectorConfig(options=["no", *MODES], translation_key="voice_mode")
                ),
                vol.Optional(
                    VOICE_NUMBER, description={"suggested_value": values.get(VOICE_NUMBER)}
                ): TextSelector(),
            }
        )
        return self.async_show_form(step_id="voz", data_schema=schema, errors=errors)

    async def async_step_alexa(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Which Echo calls, and what it is told."""
        errors: dict[str, str] = {}
        values = dict(self.config_entry.options.get(CONF_ALEXA) or {})
        if user_input is not None:
            values = {
                ALEXA_ENABLED: user_input[ALEXA_ENABLED],
                ALEXA_ENTITY: user_input.get(ALEXA_ENTITY, ""),
                ALEXA_COMMAND: user_input.get(ALEXA_COMMAND, "").strip(),
            }
            if not values[ALEXA_ENABLED] or (values[ALEXA_ENTITY] and values[ALEXA_COMMAND]):
                return self._merge({CONF_ALEXA: values})
            errors["base"] = "alexa_incomplete"
        schema = vol.Schema(
            {
                vol.Required(ALEXA_ENABLED, default=values.get(ALEXA_ENABLED, False)): BooleanSelector(),
                vol.Optional(
                    ALEXA_ENTITY, description={"suggested_value": values.get(ALEXA_ENTITY) or None}
                ): EntitySelector(
                    EntitySelectorConfig(
                        filter=[
                            {"domain": "media_player", "integration": "alexa_media"},
                            {"domain": "media_player", "integration": "alexa_devices"},
                        ]
                    )
                ),
                vol.Optional(
                    ALEXA_COMMAND, description={"suggested_value": values.get(ALEXA_COMMAND)}
                ): TextSelector(),
            }
        )
        return self.async_show_form(step_id="alexa", data_schema=schema, errors=errors)

    async def async_step_destinos(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Where to send each clip: a local copy is always kept per the grabación step.

        A transport is only attempted when its address field is filled in, so
        leaving a whole block empty simply disables it.
        """
        record = self._record()
        if user_input is not None:
            record[RECORD_SMB] = {
                "host": user_input.get("smb_host", "").strip(),
                "share": user_input.get("smb_share", "").strip(),
                "path": user_input.get("smb_path", "").strip(),
                "username": user_input.get("smb_username", ""),
                "password": user_input.get("smb_password", ""),
            }
            record[RECORD_SFTP] = {
                "host": user_input.get("sftp_host", "").strip(),
                "port": int(user_input.get("sftp_port", DEFAULT_SFTP_PORT)),
                "path": user_input.get("sftp_path", "").strip(),
                "username": user_input.get("sftp_username", ""),
                "password": user_input.get("sftp_password", ""),
            }
            record[RECORD_FTP] = {
                "host": user_input.get("ftp_host", "").strip(),
                "port": int(user_input.get("ftp_port", DEFAULT_FTP_PORT)),
                "path": user_input.get("ftp_path", "").strip(),
                "username": user_input.get("ftp_username", ""),
                "password": user_input.get("ftp_password", ""),
                "tls": user_input.get("ftp_tls", False),
            }
            record[RECORD_EMAIL] = {
                "host": user_input.get("email_host", "").strip(),
                "port": int(user_input.get("email_port", DEFAULT_SMTP_PORT)),
                "username": user_input.get("email_username", ""),
                "password": user_input.get("email_password", ""),
                "from": user_input.get("email_from", "").strip(),
                "to": user_input.get("email_to", "").strip(),
                "tls": user_input.get("email_tls", True),
            }
            return self._merge({CONF_RECORD: record})

        smb = record.get(RECORD_SMB) or {}
        sftp = record.get(RECORD_SFTP) or {}
        ftp = record.get(RECORD_FTP) or {}
        email = record.get(RECORD_EMAIL) or {}
        pw = TextSelector(TextSelectorConfig(type=TextSelectorType.PASSWORD))

        def opt(key: str, value: Any) -> Any:
            return vol.Optional(key, description={"suggested_value": value})

        port = NumberSelector(NumberSelectorConfig(min=1, max=65535, mode=NumberSelectorMode.BOX))

        schema = vol.Schema(
            {
                opt("smb_host", smb.get("host")): TextSelector(),
                opt("smb_share", smb.get("share")): TextSelector(),
                opt("smb_path", smb.get("path")): TextSelector(),
                opt("smb_username", smb.get("username")): TextSelector(),
                opt("smb_password", smb.get("password")): pw,
                opt("sftp_host", sftp.get("host")): TextSelector(),
                vol.Required("sftp_port", default=sftp.get("port", DEFAULT_SFTP_PORT)): port,
                opt("sftp_path", sftp.get("path")): TextSelector(),
                opt("sftp_username", sftp.get("username")): TextSelector(),
                opt("sftp_password", sftp.get("password")): pw,
                opt("ftp_host", ftp.get("host")): TextSelector(),
                vol.Required("ftp_port", default=ftp.get("port", DEFAULT_FTP_PORT)): port,
                opt("ftp_path", ftp.get("path")): TextSelector(),
                opt("ftp_username", ftp.get("username")): TextSelector(),
                opt("ftp_password", ftp.get("password")): pw,
                vol.Required("ftp_tls", default=ftp.get("tls", False)): BooleanSelector(),
                opt("email_host", email.get("host")): TextSelector(),
                vol.Required("email_port", default=email.get("port", DEFAULT_SMTP_PORT)): port,
                opt("email_username", email.get("username")): TextSelector(),
                opt("email_password", email.get("password")): pw,
                opt("email_from", email.get("from")): TextSelector(),
                opt("email_to", email.get("to")): TextSelector(),
                vol.Required("email_tls", default=email.get("tls", True)): BooleanSelector(),
            }
        )
        return self.async_show_form(step_id="destinos", data_schema=schema)
