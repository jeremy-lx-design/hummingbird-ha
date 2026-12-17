"""Stealth mode: every LED off."""
from __future__ import annotations

from typing import Any

from homeassistant.components.switch import SwitchEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import HummingbirdConfigEntry, HummingbirdCoordinator
from .entity import HummingbirdEntity
from .hummingbird_protocol import const


async def async_setup_entry(hass: HomeAssistant, entry: HummingbirdConfigEntry,
                            async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities([Stealth(entry.runtime_data)])


class Stealth(HummingbirdEntity, SwitchEntity):
    _attr_translation_key = "stealth"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, c: HummingbirdCoordinator) -> None:
        super().__init__(c, "stealth")

    @property
    def is_on(self) -> bool:
        return bool(self.coordinator.data["stealth"])

    async def async_turn_on(self, **kwargs: Any) -> None:
        await self.coordinator.command(const.CMD_STEALTH, on=True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.command(const.CMD_STEALTH, on=False)
