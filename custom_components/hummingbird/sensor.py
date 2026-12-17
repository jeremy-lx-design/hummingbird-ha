"""Sensors: each channel's speed and duty; the board's supply and Wi-Fi signal."""
from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
from homeassistant.const import PERCENTAGE, SIGNAL_STRENGTH_DECIBELS_MILLIWATT, EntityCategory, UnitOfElectricPotential
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddConfigEntryEntitiesCallback

from .coordinator import HummingbirdConfigEntry, HummingbirdCoordinator
from .entity import ChannelEntity, HummingbirdEntity, add_channel_entities
from .hummingbird_protocol import const


async def async_setup_entry(hass: HomeAssistant, entry: HummingbirdConfigEntry,
                            async_add_entities: AddConfigEntryEntitiesCallback) -> None:
    c = entry.runtime_data
    async_add_entities([SupplyVoltage(c), Supply(c), WifiSignal(c)])
    add_channel_entities(c, async_add_entities, lambda ch: [FanSpeed(c, "rpm", ch), FanDuty(c, "duty", ch)])


class FanSpeed(ChannelEntity, SensorEntity):
    _attr_translation_key = "fan_speed"
    _attr_native_unit_of_measurement = "rpm"
    _attr_state_class = SensorStateClass.MEASUREMENT

    @property
    def native_value(self) -> int:
        return int(self.chan["rpm"])


class FanDuty(ChannelEntity, SensorEntity):
    _attr_translation_key = "fan_duty"
    _attr_native_unit_of_measurement = PERCENTAGE
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False

    @property
    def native_value(self) -> int:
        return int(self.chan["duty"])


class SupplyVoltage(HummingbirdEntity, SensorEntity):
    _attr_translation_key = "supply_voltage"
    _attr_device_class = SensorDeviceClass.VOLTAGE
    _attr_native_unit_of_measurement = UnitOfElectricPotential.MILLIVOLT
    _attr_suggested_unit_of_measurement = UnitOfElectricPotential.VOLT
    _attr_suggested_display_precision = 1
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, c: HummingbirdCoordinator) -> None:
        super().__init__(c, "vbus")

    @property
    def native_value(self) -> int:
        return int(self.coordinator.data["vbus_mv"])


class Supply(HummingbirdEntity, SensorEntity):
    _attr_translation_key = "supply"
    _attr_device_class = SensorDeviceClass.ENUM
    _attr_options = [s.lower() for s in const.SUPPLY_NAMES]
    _attr_entity_category = EntityCategory.DIAGNOSTIC

    def __init__(self, c: HummingbirdCoordinator) -> None:
        super().__init__(c, "supply")

    @property
    def native_value(self) -> str:
        return str(self.coordinator.data["supply"]).lower()


class WifiSignal(HummingbirdEntity, SensorEntity):
    _attr_translation_key = "wifi_signal"
    _attr_device_class = SensorDeviceClass.SIGNAL_STRENGTH
    _attr_native_unit_of_measurement = SIGNAL_STRENGTH_DECIBELS_MILLIWATT
    _attr_state_class = SensorStateClass.MEASUREMENT
    _attr_entity_category = EntityCategory.DIAGNOSTIC
    _attr_entity_registry_enabled_default = False

    def __init__(self, c: HummingbirdCoordinator) -> None:
        super().__init__(c, "rssi")

    @property
    def native_value(self) -> int:
        return int(self.coordinator.data["rssi"])
