"""Connection probing uses the same worker as normal Modbus traffic."""

import thermia_genesis_modbus.const as thermiaconst
from custom_components.thermiagenesis.const import DOMAIN
from homeassistant import config_entries
from homeassistant.const import CONF_MODEL
from homeassistant.data_entry_flow import FlowResultType


async def test_config_flow_preserves_connection_and_optional_model(
    hass, pump, connection
):
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}
    )
    assert result["type"] is FlowResultType.FORM
    result = await hass.config_entries.flow.async_configure(
        result["flow_id"], user_input={**connection, CONF_MODEL: " Calibra Eco 8 "}
    )
    assert result["type"] is FlowResultType.CREATE_ENTRY
    assert result["data"] == {**connection, CONF_MODEL: "Calibra Eco 8"}
    await hass.async_block_till_done()
    assert pump.async_read.call_args_list[0].args[0] == (
        thermiaconst.ATTR_COIL_ENABLE_HEAT,
    )
    assert pump.async_close.await_count >= 1


async def test_config_flow_rejects_an_empty_reply(hass, pump, connection):
    pump.async_read.return_value = {}
    pump.async_read.side_effect = None
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}, data=connection
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "connection_error"}
    pump.async_close.assert_awaited_once()


async def test_config_flow_handles_connection_failure(hass, pump, connection):
    pump.async_read.side_effect = ConnectionError("Pump offline")
    result = await hass.config_entries.flow.async_init(
        DOMAIN, context={"source": config_entries.SOURCE_USER}, data=connection
    )
    assert result["type"] is FlowResultType.FORM
    assert result["errors"] == {"base": "connection_error"}
    pump.async_close.assert_awaited_once()
