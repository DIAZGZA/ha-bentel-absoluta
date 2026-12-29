"""Dashboard card and the unified "Bentel" side panel, loaded by the
integration itself."""

from __future__ import annotations

import logging
import os
from pathlib import Path

from aiohttp import ClientError, ClientTimeout
from homeassistant.components import frontend
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.storage import Store
from homeassistant.loader import async_get_integration

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

CARD = "bentel-absoluta-card.js"
PANEL = "bentel-panel.js"
PANEL_URL_PATH = "bentel"
# The add-ons whose own sidebar entry the unified panel replaces.
_TIDY_SUFFIXES = ("cra_receptora", "boss_abs_install")
_SUPERVISOR = "http://supervisor"


async def async_register_card(hass: HomeAssistant) -> None:
    """Load the card in every dashboard, with no resource to add by hand."""
    url = f"/{DOMAIN}/{CARD}"
    path = str(Path(__file__).parent / "www" / CARD)
    await hass.http.async_register_static_paths([StaticPathConfig(url, path, False)])
    version = (await async_get_integration(hass, DOMAIN)).version
    add_extra_js_url(hass, f"{url}?v={version}")


async def async_register_panel(hass: HomeAssistant) -> None:
    """Register one sidebar entry, "Bentel", that holds the three sub-screens.

    Additive and idempotent: an existing install gets the new panel on its own
    the next time it starts, without touching any stored data.
    """
    url = f"/{DOMAIN}/{PANEL}"
    path = str(Path(__file__).parent / "www" / PANEL)
    await hass.http.async_register_static_paths([StaticPathConfig(url, path, False)])
    version = (await async_get_integration(hass, DOMAIN)).version
    if PANEL_URL_PATH in hass.data.get(frontend.DATA_PANELS, {}):
        frontend.async_remove_panel(hass, PANEL_URL_PATH)
    frontend.async_register_built_in_panel(
        hass,
        component_name="custom",
        sidebar_title="Bentel",
        sidebar_icon="mdi:shield-home",
        frontend_url_path=PANEL_URL_PATH,
        require_admin=False,
        config={
            "_panel_custom": {
                "name": "bentel-panel",
                "embed_iframe": False,
                "trust_external": False,
                "module_url": f"{url}?v={version}",
            }
        },
    )


async def async_tidy_sidebar(hass: HomeAssistant) -> None:
    """Move the CRA and ABS add-ons under the unified panel: hide their own
    sidebar entries so the bar is not cluttered. Runs once, is reversible (the
    add-on's "Show in sidebar" toggle re-enables it), and never touches data.
    """
    store: Store[dict] = Store(hass, 1, f"{DOMAIN}_sidebar_tidy")
    if (await store.async_load() or {}).get("done"):
        return
    token = os.environ.get("SUPERVISOR_TOKEN") or os.environ.get("HASSIO_TOKEN")
    if not token:
        return
    session = async_get_clientsession(hass)
    headers = {"Authorization": f"Bearer {token}"}
    timeout = ClientTimeout(total=10)
    try:
        async with session.get(f"{_SUPERVISOR}/addons", headers=headers, timeout=timeout) as resp:
            addons = (await resp.json()).get("data", {}).get("addons", [])
    except (ClientError, TimeoutError, ValueError) as err:
        _LOGGER.debug("Could not list add-ons to tidy the sidebar: %s", err)
        return
    # The /addons list does not carry the `ingress` flag (only /info does), so
    # match by slug alone and just attempt to hide the panel - harmless for a
    # non-ingress add-on. Mark done only once *every* target was hidden (or none
    # match), so a first boot before the add-ons exist, or a partial failure,
    # keeps retrying on later starts instead of giving up.
    targets = [a for a in addons if str(a.get("slug", "")).endswith(_TIDY_SUFFIXES)]
    hidden = 0
    for addon in targets:
        slug = str(addon.get("slug", ""))
        try:
            async with session.post(
                f"{_SUPERVISOR}/addons/{slug}/options",
                headers=headers,
                json={"ingress_panel": False},
                timeout=timeout,
            ) as resp:
                if resp.status == 200:
                    hidden += 1
                    _LOGGER.info("Hid the sidebar entry of %s (now under the Bentel panel)", slug)
                else:
                    _LOGGER.debug("Hiding %s returned HTTP %s", slug, resp.status)
        except (ClientError, TimeoutError) as err:
            _LOGGER.debug("Could not hide the sidebar entry of %s: %s", slug, err)
    if not targets or hidden == len(targets):
        await store.async_save({"done": True})
