"""Set up a Hummingbird: found on the network (zeroconf) or by address, then paired with a press on BOOT."""
from __future__ import annotations

import asyncio
from collections.abc import Mapping
from typing import Any

import voluptuous as vol
from homeassistant.config_entries import SOURCE_REAUTH, ConfigFlow, ConfigFlowResult
from homeassistant.const import CONF_HOST
from homeassistant.helpers.aiohttp_client import async_get_clientsession
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo

from .const import CONF_TOKEN, DOMAIN
from .hummingbird_protocol import CannotConnect, HummingbirdClient, HummingbirdError, PairTimeout, const


class HummingbirdConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    def __init__(self) -> None:
        self._host: str | None = None
        self._name = "Hummingbird"
        self._pair_task: asyncio.Task[str] | None = None
        self._token: str | None = None

    def _client(self, token: str | None = None) -> HummingbirdClient:
        return HummingbirdClient(async_get_clientsession(self.hass), self._host, token)

    # ------------------------------------------------------------ finding the board
    async def async_step_zeroconf(self, discovery_info: ZeroconfServiceInfo) -> ConfigFlowResult:
        board = discovery_info.properties.get("id")
        if not board:
            return self.async_abort(reason="not_hummingbird")
        self._host = str(discovery_info.ip_address)
        self._name = discovery_info.properties.get("name") or self._name
        await self.async_set_unique_id(board)
        self._abort_if_unique_id_configured(updates={CONF_HOST: self._host})     # follows DHCP changes
        self.context["title_placeholders"] = {"name": self._name}
        return await self.async_step_confirm()

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            self._host = user_input[CONF_HOST].strip()
            try:
                info = await self._client().info()
            except HummingbirdError:
                errors["base"] = "cannot_connect"
            else:
                self._name = info.get("name", self._name)
                await self.async_set_unique_id(info["id"])
                self._abort_if_unique_id_configured(updates={CONF_HOST: self._host})
                return await self.async_step_confirm()
        return self.async_show_form(step_id="user", data_schema=vol.Schema({vol.Required(CONF_HOST): str}),
                                    errors=errors)

    async def async_step_confirm(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        """Ask the user to get ready: submitting opens the 30 s window for the BOOT press."""
        if user_input is not None:
            return await self.async_step_pair()
        return self.async_show_form(step_id="confirm",
                                    description_placeholders={"name": self._name, "seconds": str(const.PAIR_TIMEOUT_S)})

    # ------------------------------------------------------------ pairing
    async def async_step_pair(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if self._pair_task is None:
            self._pair_task = self.hass.async_create_task(self._client().pair("Home Assistant"))
        if not self._pair_task.done():
            return self.async_show_progress(step_id="pair", progress_action="press_boot", progress_task=self._pair_task,
                                            description_placeholders={"name": self._name,
                                                                      "seconds": str(const.PAIR_TIMEOUT_S)})
        task, self._pair_task = self._pair_task, None
        try:
            self._token = task.result()
        except PairTimeout:
            return self.async_show_progress_done(next_step_id="pair_timeout")
        except CannotConnect:
            return self.async_show_progress_done(next_step_id="pair_failed")
        return self.async_show_progress_done(next_step_id="finish")

    async def async_step_pair_timeout(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if user_input is not None:
            return await self.async_step_pair()
        return self.async_show_form(step_id="pair_timeout", description_placeholders={"name": self._name})

    async def async_step_pair_failed(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_abort(reason="cannot_connect")

    async def async_step_finish(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        data = {CONF_HOST: self._host, CONF_TOKEN: self._token}
        if self.source == SOURCE_REAUTH:
            return self.async_update_reload_and_abort(self._get_reauth_entry(), data_updates=data)
        return self.async_create_entry(title=self._name, data=data)

    # ------------------------------------------------------------ the board forgot our token
    async def async_step_reauth(self, entry_data: Mapping[str, Any]) -> ConfigFlowResult:
        self._host = entry_data[CONF_HOST]
        self._name = self._get_reauth_entry().title
        return await self.async_step_confirm()
