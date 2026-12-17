"""Identify: the channel LEDs chase for 3 s."""
from __future__ import annotations

from homeassistant.components.button import ButtonDeviceClass, ButtonEntity
from homeassistant.const import EntityCategory
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import HummingbirdConfigEntry, HummingbirdCoordinator
from .entity import HummingbirdEntity
from .hummingbird_protocol import const


async def async_setup_entry(hass: HomeAssistant, entry: HummingbirdConfigEntry,
                            async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    async_add_entities([Identify(entry.runtime_data)])


class Identify(HummingbirdEntity, ButtonEntity):
    _attr_device_class = ButtonDeviceClass.IDENTIFY
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, c: HummingbirdCoordinator) -> None:
        super().__init__(c, "identify")

    async def async_press(self) -> None:
        await self.coordinator.command(const.CMD_IDENTIFY)
