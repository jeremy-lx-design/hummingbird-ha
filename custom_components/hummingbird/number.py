"""Numbers: each channel's exact target speed; the LED brightness."""
from __future__ import annotations

from homeassistant.components.number import NumberEntity, NumberMode
from homeassistant.const import PERCENTAGE, EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import HummingbirdConfigEntry, HummingbirdCoordinator
from .entity import ChannelEntity, HummingbirdEntity, add_channel_entities
from .hummingbird_protocol import const


async def async_setup_entry(hass: HomeAssistant, entry: HummingbirdConfigEntry,
                            async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    c = entry.runtime_data
    async_add_entities([LedBrightness(c)])
    add_channel_entities(c, async_add_entities, lambda ch: [TargetSpeed(c, "target", ch)])


class TargetSpeed(ChannelEntity, NumberEntity):
    """RPM to hold. Unknown while at MAX or on a fixed duty; 0 = off."""

    _attr_translation_key = "target_speed"
    _attr_native_unit_of_measurement = "rpm"
    _attr_native_min_value = 0
    _attr_native_max_value = 10000
    _attr_native_step = 10
    _attr_mode = NumberMode.BOX
    _attr_entity_category = EntityCategory.CONFIG

    @property
    def native_value(self) -> int | None:
        t = int(self.chan["target"])
        return None if t in (const.TARGET_MAX, const.TARGET_MANUAL) else t

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.command(const.CMD_FAN, ch=self.ch, rpm=int(value))


class LedBrightness(HummingbirdEntity, NumberEntity):
    _attr_translation_key = "led_brightness"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_native_min_value = 1
    _attr_native_max_value = 100
    _attr_native_step = 1
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, c: HummingbirdCoordinator) -> None:
        super().__init__(c, "brightness")

    @property
    def native_value(self) -> int:
        return int(self.coordinator.data["brightness"])

    async def async_set_native_value(self, value: float) -> None:
        await self.coordinator.command(const.CMD_BRIGHTNESS, pct=int(value))
