"""One fan entity per channel: on/off and speed as % of the fan's top speed."""
from __future__ import annotations

from typing import Any

from homeassistant.components.fan import FanEntity, FanEntityFeature
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import HummingbirdConfigEntry
from .entity import ChannelEntity, add_channel_entities
from .hummingbird_protocol import const


async def async_setup_entry(hass: HomeAssistant, entry: HummingbirdConfigEntry,
                            async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    c = entry.runtime_data
    add_channel_entities(c, async_add_entities, lambda ch: [HummingbirdFan(c, "fan", ch)])


class HummingbirdFan(ChannelEntity, FanEntity):
    _attr_translation_key = "fan"
    _attr_supported_features = FanEntityFeature.SET_SPEED | FanEntityFeature.TURN_ON | FanEntityFeature.TURN_OFF

    @property
    def is_on(self) -> bool:
        return bool(self.chan["on"])

    @property
    def percentage(self) -> int:
        return int(self.chan["pct"]) if self.chan["on"] else 0

    async def async_turn_on(self, percentage: int | None = None, preset_mode: str | None = None, **kwargs: Any) -> None:
        if percentage:
            await self.coordinator.command(const.CMD_FAN, ch=self.ch, pct=percentage)
        else:
            await self.coordinator.command(const.CMD_FAN, ch=self.ch, on=True)

    async def async_turn_off(self, **kwargs: Any) -> None:
        await self.coordinator.command(const.CMD_FAN, ch=self.ch, on=False)

    async def async_set_percentage(self, percentage: int) -> None:
        await self.coordinator.command(const.CMD_FAN, ch=self.ch, pct=percentage)
