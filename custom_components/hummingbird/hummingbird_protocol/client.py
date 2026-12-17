"""Async client for the Hummingbird local network API (lan.md). Needs aiohttp."""
from __future__ import annotations

import asyncio
import json
import logging
from collections.abc import Awaitable, Callable
from typing import Any

import aiohttp

from . import const

_LOG = logging.getLogger(__name__)
TIMEOUT = aiohttp.ClientTimeout(total=10)


class HummingbirdError(Exception):
    """Base error."""


class CannotConnect(HummingbirdError):
    """The board did not answer."""


class InvalidAuth(HummingbirdError):
    """The board refused our token (paired again elsewhere and cleared, or never paired)."""


class PairTimeout(HummingbirdError):
    """Nobody pressed BOOT within the pairing window."""


class HummingbirdClient:
    """One board. `host` is an IP or `hummingbird-xxxx.local`; `token` comes from `pair()`."""

    def __init__(self, session: aiohttp.ClientSession, host: str, token: str | None = None,
                 port: int = const.LAN_PORT) -> None:
        self._session = session
        self.host = host
        self.port = port
        self.token = token

    @property
    def _base(self) -> str:
        return f"http://{self.host}:{self.port}"

    @property
    def _headers(self) -> dict[str, str]:
        return {"Authorization": f"Bearer {self.token}"} if self.token else {}

    async def _request(self, method: str, path: str, body: dict | None = None,
                       ok: tuple[int, ...] = (200,)) -> tuple[int, Any]:
        try:
            async with self._session.request(method, self._base + path, json=body, headers=self._headers,
                                             timeout=TIMEOUT) as r:
                data = await r.json(content_type=None)
                if r.status == 401:
                    raise InvalidAuth
                if r.status not in ok:
                    raise HummingbirdError(f"{path}: HTTP {r.status} {data}")
                return r.status, data
        except (aiohttp.ClientError, asyncio.TimeoutError, json.JSONDecodeError) as e:
            raise CannotConnect(f"{self.host}: {e}") from e

    async def info(self) -> dict:
        return (await self._request("GET", const.LAN_PATH_INFO))[1]

    async def state(self) -> dict:
        return (await self._request("GET", const.LAN_PATH_STATE))[1]

    async def pair(self, client: str = "python") -> str:
        """Open the pairing window and wait for the BOOT press. Returns the token (also kept in self.token)."""
        loop = asyncio.get_running_loop()
        end = loop.time() + const.PAIR_TIMEOUT_S + 5
        while loop.time() < end:
            status, d = await self._request("POST", const.LAN_PATH_PAIR, {"client": client}, ok=(200, 408))
            if d.get("status") == "ok":
                self.token = d["token"]
                return self.token
            if status == 408:
                raise PairTimeout
            await asyncio.sleep(1)
        raise PairTimeout

    async def command(self, cmd: str, **args: Any) -> None:
        _, d = await self._request("POST", const.LAN_PATH_COMMAND, {"cmd": cmd, **args}, ok=(200, 400))
        if "error" in d:
            raise HummingbirdError(d["error"])

    # convenience
    async def fan_on(self, ch: int, on: bool) -> None:
        await self.command(const.CMD_FAN, ch=ch, on=on)

    async def fan_pct(self, ch: int, pct: int) -> None:
        await self.command(const.CMD_FAN, ch=ch, pct=pct)

    async def fan_rpm(self, ch: int, rpm: int) -> None:
        await self.command(const.CMD_FAN, ch=ch, rpm=rpm)

    async def run(self, on_state: Callable[[dict], Any], on_available: Callable[[bool], Any] | None = None,
                  on_info: Callable[[dict], Any] | None = None) -> None:
        """Keep a WebSocket open and call on_state for every state pushed; reconnects forever (cancel the task to
        stop). Raises InvalidAuth if the token is refused, so the caller can ask the user to pair again."""
        backoff = 1
        while True:
            try:
                async with self._session.ws_connect(self._base + const.LAN_PATH_WS, headers=self._headers,
                                                    heartbeat=30, timeout=aiohttp.ClientWSTimeout(ws_close=5)) as ws:
                    backoff = 1
                    if on_available:
                        await _call(on_available, True)
                    async for msg in ws:
                        if msg.type != aiohttp.WSMsgType.TEXT:
                            continue
                        m = json.loads(msg.data)
                        kind = m.pop("type", None)
                        if kind == "state":
                            await _call(on_state, m)
                        elif kind == "info" and on_info:
                            await _call(on_info, m)
                        elif kind == "error":
                            _LOG.warning("%s refused a command: %s", self.host, m.get("error"))
            except aiohttp.WSServerHandshakeError as e:
                if e.status == 401:
                    raise InvalidAuth from e
                _LOG.debug("%s: websocket handshake: %s", self.host, e)
            except (aiohttp.ClientError, asyncio.TimeoutError, json.JSONDecodeError, OSError) as e:
                _LOG.debug("%s: websocket: %s", self.host, e)
            if on_available:
                await _call(on_available, False)
            await asyncio.sleep(backoff)
            backoff = min(backoff * 2, 30)


async def _call(fn: Callable, *args: Any) -> None:
    r = fn(*args)
    if isinstance(r, Awaitable):
        await r
