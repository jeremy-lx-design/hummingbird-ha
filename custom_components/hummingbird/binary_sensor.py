"""A stall alarm per channel: driven at 20 % or more but not turning."""
from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import HummingbirdConfigEntry
from .entity import ChannelEntity, add_channel_entities


async def async_setup_entry(hass: HomeAssistant, entry: HummingbirdConfigEntry,
                            async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    c = entry.runtime_data
    add_channel_entities(c, async_add_entities, lambda ch: [FanStalled(c, "stall", ch)])


class FanStalled(ChannelEntity, BinarySensorEntity):
    _attr_translation_key = "fan_stalled"
    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    @property
    def is_on(self) -> bool:
        return self.chan["state"] == "stalled"
