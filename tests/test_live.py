"""Against the real board on the network (pairing is mocked: it needs a finger on BOOT)."""
import asyncio
from ipaddress import ip_address
from unittest.mock import patch

import pytest
from homeassistant import config_entries
from homeassistant.const import CONF_HOST
from homeassistant.data_entry_flow import FlowResultType
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.service_info.zeroconf import ZeroconfServiceInfo
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.hummingbird.const import CONF_TOKEN, DOMAIN
from .conftest import BOARD, HOST, TOKEN

PAIR = "custom_components.hummingbird.config_flow.HummingbirdClient.pair"
ZC = ZeroconfServiceInfo(ip_address=ip_address(HOST or "192.0.2.10"), ip_addresses=[ip_address(HOST or "192.0.2.10")], port=80,
                         hostname="hummingbird-57dc.local.", type="_hummingbird._tcp.local.",
                         name="Hummingbird 57DC._hummingbird._tcp.local.",
                         properties={"id": BOARD, "name": "Hummingbird 57DC", "fw": "0.9.0", "api": "1"})


async def _through_pairing(hass, result):
    assert result["type"] is FlowResultType.FORM and result["step_id"] == "confirm", result
    with patch(PAIR, return_value=TOKEN):
        result = await hass.config_entries.flow.async_configure(result["flow_id"], {})
        if result["type"] is FlowResultType.SHOW_PROGRESS:
            await hass.async_block_till_done()
            result = await hass.config_entries.flow.async_configure(result["flow_id"])
    return result


@pytest.mark.enable_socket
@pytest.mark.allow_hosts([HOST, "127.0.0.1"])
async def test_zeroconf_flow(hass):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_ZEROCONF}, data=ZC)
    result = await _through_pairing(hass, result)
    assert result["type"] is FlowResultType.CREATE_ENTRY, result
    assert result["title"] == "Hummingbird 57DC"
    assert result["data"] == {CONF_HOST: HOST, CONF_TOKEN: TOKEN}
    assert result["result"].unique_id == BOARD
    # discovered again: no second entry
    again = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_ZEROCONF}, data=ZC)
    assert again["type"] is FlowResultType.ABORT and again["reason"] == "already_configured"
    await hass.config_entries.async_unload(result["result"].entry_id)


@pytest.mark.enable_socket
@pytest.mark.allow_hosts([HOST, "127.0.0.1"])
async def test_user_flow_and_bad_host(hass):
    result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": config_entries.SOURCE_USER})
    bad = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_HOST: "192.0.2.1"})
    assert bad["errors"] == {"base": "cannot_connect"}
    result = await hass.config_entries.flow.async_configure(result["flow_id"], {CONF_HOST: HOST})
    result = await _through_pairing(hass, result)
    assert result["type"] is FlowResultType.CREATE_ENTRY, result
    await hass.config_entries.async_unload(result["result"].entry_id)


@pytest.mark.enable_socket
@pytest.mark.allow_hosts([HOST, "127.0.0.1"])
async def test_entities_live(hass):
    entry = MockConfigEntry(domain=DOMAIN, unique_id=BOARD, title="Hummingbird 57DC",
                            data={CONF_HOST: HOST, CONF_TOKEN: TOKEN})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    for _ in range(30):                          # wait for the websocket
        await asyncio.sleep(0.2)
        if entry.runtime_data.connected:
            break
    ents = sorted(e.entity_id for e in er.async_entries_for_config_entry(er.async_get(hass), entry.entry_id))
    print("\nentities:", ents)
    fan = hass.states.get("fan.hummingbird_57dc_fan_1")
    print("fan 1:", fan.state, fan.attributes.get("percentage"))
    print("speed:", hass.states.get("sensor.hummingbird_57dc_fan_1_speed").state,
          "| voltage:", hass.states.get("sensor.hummingbird_57dc_supply_voltage").state,
          "| supply:", hass.states.get("sensor.hummingbird_57dc_supply").state,
          "| target:", hass.states.get("number.hummingbird_57dc_fan_1_target_speed").state)
    assert fan.state == "on"
    before = entry.runtime_data.channel(1)["target"]
    await hass.services.async_call("fan", "set_percentage", {"entity_id": fan.entity_id, "percentage": 70}, blocking=True)
    await asyncio.sleep(1.5); await hass.async_block_till_done()
    fan = hass.states.get("fan.hummingbird_57dc_fan_1")
    print("after set 70 %:", fan.attributes.get("percentage"), "| target:", hass.states.get("number.hummingbird_57dc_fan_1_target_speed").state)
    assert fan.attributes.get("percentage") == 70
    await hass.services.async_call("number", "set_value", {"entity_id": "number.hummingbird_57dc_fan_1_target_speed", "value": before}, blocking=True)
    await asyncio.sleep(1.5); await hass.async_block_till_done()
    print("restored target:", hass.states.get("number.hummingbird_57dc_fan_1_target_speed").state)
    assert await hass.config_entries.async_unload(entry.entry_id)
