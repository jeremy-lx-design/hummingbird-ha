"""Base entity: one device per board; channel entities appear when a channel comes into use."""
from __future__ import annotations

from collections.abc import Callable, Iterable
from typing import Any

from homeassistant.core import callback
from homeassistant.helpers.device_registry import CONNECTION_NETWORK_MAC, DeviceInfo, format_mac
from homeassistant.helpers.entity import Entity
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN, MANUFACTURER, MODEL
from .coordinator import HummingbirdCoordinator


class HummingbirdEntity(CoordinatorEntity[HummingbirdCoordinator]):
    _attr_has_entity_name = True

    def __init__(self, coordinator: HummingbirdCoordinator, key: str) -> None:
        super().__init__(coordinator)
        board = coordinator.config_entry.unique_id
        self._attr_unique_id = f"{board}_{key}"
        info = coordinator.info
        mac = ":".join(board[i:i + 2] for i in range(0, 12, 2))
        self._attr_device_info = DeviceInfo(
            identifiers={(DOMAIN, board)},
            connections={(CONNECTION_NETWORK_MAC, format_mac(mac))},
            name=info.get("name", "Hummingbird"),
            manufacturer=MANUFACTURER,
            model=MODEL,
            sw_version=info.get("fw"),
            hw_version=info.get("hw"),
            configuration_url=f"http://{coordinator.client.host}/api/info",
        )

    @property
    def available(self) -> bool:
        return super().available and self.coordinator.connected


class ChannelEntity(HummingbirdEntity):
    """An entity for fan channel `ch` (1..8)."""

    def __init__(self, coordinator: HummingbirdCoordinator, key: str, ch: int) -> None:
        super().__init__(coordinator, f"{key}{ch}")
        self.ch = ch
        self._attr_translation_placeholders = {"channel": str(ch)}

    @property
    def chan(self) -> dict[str, Any]:
        return self.coordinator.channel(self.ch)


def add_channel_entities(coordinator: HummingbirdCoordinator, async_add_entities: AddConfigEntryEntitiesCallback,
                         make: Callable[[int], Iterable[Entity]]) -> None:
    """Add entities for every channel in use, now and whenever another one comes into use."""
    added: set[int] = set()

    @callback
    def check() -> None:
        new = coordinator.used_channels() - added
        if new:
            added.update(new)
            async_add_entities([e for ch in sorted(new) for e in make(ch)])

    check()
    coordinator.config_entry.async_on_unload(coordinator.async_add_listener(check))
