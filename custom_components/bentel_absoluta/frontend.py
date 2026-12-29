"""Dashboard card and the unified "Bentel" side panel, loaded by the
integration itself."""

from __future__ import annotations

import logging
from pathlib import Path

from aiohasupervisor import SupervisorError
from aiohasupervisor.models import AddonsOptions
from homeassistant.components import frontend
from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.helpers.hassio import is_hassio
from homeassistant.helpers.storage import Store
from homeassistant.loader import async_get_integration

from .const import DOMAIN

_LOGGER = logging.getLogger(__name__)

CARD = "bentel-absoluta-card.js"
PANEL = "bentel-panel.js"
PANEL_URL_PATH = "bentel"
# The add-ons whose own sidebar entry the unified panel replaces.
_TIDY_SUFFIXES = ("cra_receptora", "boss_abs_install")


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
    if not is_hassio(hass):
        return
    # Use Core's own Supervisor client (the SUPERVISOR_TOKEN HTTP calls are
    # deprecated and stop working in Home Assistant 2027.6). Imported here so a
    # Core-only install (no Supervisor) never loads the hassio component.
    from homeassistant.components.hassio import get_supervisor_client

    client = get_supervisor_client(hass)
    try:
        addons = await client.addons.list()
    except SupervisorError as err:
        _LOGGER.debug("Could not list add-ons to tidy the sidebar: %s", err)
        return
    # Match by slug alone and just attempt to hide the panel - harmless for a
    # non-ingress add-on. Mark done only once *every* target was hidden (or none
    # match), so a first boot before the add-ons exist, or a partial failure,
    # keeps retrying on later starts instead of giving up.
    targets = [a for a in addons if str(a.slug or "").endswith(_TIDY_SUFFIXES)]
    hidden = 0
    for addon in targets:
        try:
            await client.addons.set_addon_options(
                addon.slug, AddonsOptions(ingress_panel=False)
            )
            hidden += 1
            _LOGGER.info("Hid the sidebar entry of %s (now under the Bentel panel)", addon.slug)
        except SupervisorError as err:
            _LOGGER.debug("Could not hide the sidebar entry of %s: %s", addon.slug, err)
    if not targets or hidden == len(targets):
        await store.async_save({"done": True})
