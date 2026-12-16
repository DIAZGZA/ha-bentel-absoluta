"""Dashboard card, loaded by the integration itself."""

from __future__ import annotations

from pathlib import Path

from homeassistant.components.frontend import add_extra_js_url
from homeassistant.components.http import StaticPathConfig
from homeassistant.core import HomeAssistant
from homeassistant.loader import async_get_integration

from .const import DOMAIN

CARD = "bentel-absoluta-card.js"


async def async_register_card(hass: HomeAssistant) -> None:
    """Load the card in every dashboard, with no resource to add by hand."""
    url = f"/{DOMAIN}/{CARD}"
    path = str(Path(__file__).parent / "www" / CARD)
    await hass.http.async_register_static_paths([StaticPathConfig(url, path, False)])
    version = (await async_get_integration(hass, DOMAIN)).version
    add_extra_js_url(hass, f"{url}?v={version}")
