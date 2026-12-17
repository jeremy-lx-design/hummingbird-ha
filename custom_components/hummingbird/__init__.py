"""Hummingbird fan controller: local push over the board's own API (no cloud, no broker)."""
from __future__ import annotations

from homeassistant.const import CONF_HOST, Platform
from homeassistant.core import HomeAssistant
from homeassistant.helpers.aiohttp_client import async_get_clientsession

from .const import CONF_TOKEN
from .coordinator import HummingbirdConfigEntry, HummingbirdCoordinator
from .hummingbird_protocol import HummingbirdClient

PLATFORMS = [Platform.BINARY_SENSOR, Platform.BUTTON, Platform.FAN, Platform.NUMBER, Platform.SENSOR, Platform.SWITCH]


async def async_setup_entry(hass: HomeAssistant, entry: HummingbirdConfigEntry) -> bool:
    client = HummingbirdClient(async_get_clientsession(hass), entry.data[CONF_HOST], entry.data[CONF_TOKEN])
    coordinator = HummingbirdCoordinator(hass, entry, client)
    await coordinator.async_config_entry_first_refresh()     # NotReady if unreachable, reauth if token refused
    entry.runtime_data = coordinator
    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    coordinator.start_push()
    return True


async def async_unload_entry(hass: HomeAssistant, entry: HummingbirdConfigEntry) -> bool:
    entry.runtime_data.stop_push()
    return await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
