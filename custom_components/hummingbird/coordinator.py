"""Keeps one board's state: a WebSocket pushes it, commands go over HTTP."""
from __future__ import annotations

import asyncio
import logging
from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import ConfigEntryAuthFailed, HomeAssistantError
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator, UpdateFailed

from .const import DOMAIN
from .hummingbird_protocol import CannotConnect, HummingbirdClient, HummingbirdError, InvalidAuth

_LOGGER = logging.getLogger(__name__)

type HummingbirdConfigEntry = ConfigEntry[HummingbirdCoordinator]


class HummingbirdCoordinator(DataUpdateCoordinator[dict[str, Any]]):
    """`data` is the board's state (protocol/lan.md); `info` its info. No polling: the board pushes."""

    config_entry: HummingbirdConfigEntry

    def __init__(self, hass: HomeAssistant, entry: HummingbirdConfigEntry, client: HummingbirdClient) -> None:
        super().__init__(hass, _LOGGER, config_entry=entry, name=f"{DOMAIN} {client.host}", update_interval=None)
        self.client = client
        self.info: dict[str, Any] = {}
        self.connected = False
        self._task: asyncio.Task | None = None

    async def _async_update_data(self) -> dict[str, Any]:
        try:
            if not self.info:
                self.info = await self.client.info()
            return await self.client.state()
        except InvalidAuth as err:
            raise ConfigEntryAuthFailed("the board refused our token: press BOOT to pair again") from err
        except CannotConnect as err:
            raise UpdateFailed(str(err)) from err

    # ------------------------------------------------------------ push
    @callback
    def start_push(self) -> None:
        self._task = self.config_entry.async_create_background_task(self.hass, self._run(), f"{DOMAIN} push")

    @callback
    def stop_push(self) -> None:
        if self._task:
            self._task.cancel()

    async def _run(self) -> None:
        try:
            await self.client.run(self._on_state, self._on_available, self._on_info)
        except InvalidAuth:
            self.connected = False
            self.async_update_listeners()
            self.config_entry.async_start_reauth(self.hass)

    def _on_state(self, state: dict[str, Any]) -> None:
        self.async_set_updated_data(state)

    def _on_info(self, info: dict[str, Any]) -> None:
        self.info = info

    def _on_available(self, up: bool) -> None:
        if up != self.connected:
            _LOGGER.info("%s %s", self.client.host, "connected" if up else "lost: reconnecting")
            self.connected = up
            self.async_update_listeners()

    # ------------------------------------------------------------ commands
    async def command(self, cmd: str, **args: Any) -> None:
        try:
            await self.client.command(cmd, **args)
        except InvalidAuth as err:
            self.config_entry.async_start_reauth(self.hass)
            raise HomeAssistantError("Hummingbird refused our token: pair again") from err
        except HummingbirdError as err:
            raise HomeAssistantError(f"Hummingbird: {err}") from err

    def channel(self, ch: int) -> dict[str, Any]:
        return self.data["ch"][ch - 1]

    def used_channels(self) -> set[int]:
        return {i + 1 for i, c in enumerate(self.data.get("ch", [])) if c.get("used")}
