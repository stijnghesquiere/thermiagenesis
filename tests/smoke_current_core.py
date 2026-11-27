"""Exercise the native climate API on Core 2026.11 without the older pytest helper.

Run with: python -m tests.smoke_current_core
"""

import asyncio
import json
import tempfile
from types import SimpleNamespace
from unittest.mock import AsyncMock
from unittest.mock import Mock
from unittest.mock import patch

import thermia_genesis_modbus
import thermia_genesis_modbus.const as thermiaconst
from homeassistant.const import __version__ as core_version
from homeassistant.core import HomeAssistant

from custom_components.thermiagenesis.climate import ThermiaClimateSensor
from custom_components.thermiagenesis.modbus import ThermiaModbusClient


async def main():
    """Check the actual current Core entity interface and the new library."""
    with tempfile.TemporaryDirectory() as config_dir:
        hass = HomeAssistant(config_dir)
        data = {
            thermiaconst.ATTR_INPUT_ROOM_TEMPERATURE_SENSOR: 21.5,
            thermiaconst.ATTR_HOLDING_COMFORT_WHEEL_SETTING: 19,
            thermiaconst.ATTR_HOLDING_START_TEMPERATURE_TAP_WATER: 40,
            thermiaconst.ATTR_HOLDING_STOP_TEMPERATURE_TAP_WATER: 52,
            thermiaconst.ATTR_COIL_ENABLE_HEAT: True,
            thermiaconst.ATTR_COIL_ENABLE_TAP_WATER: True,
            thermiaconst.ATTR_INPUT_FIRST_PRIORITISED_DEMAND: "Heat",
        }
        coordinator = SimpleNamespace(data=data, _async_set_data=AsyncMock())
        heat = ThermiaClimateSensor(coordinator, "heat", {})
        heat.hass = hass
        attributes = heat.state_attributes
        assert attributes["current_temperature"] == 21.5
        assert attributes["temperature"] == 19
        assert heat.native_temperature_unit == "°C"
        water = ThermiaClimateSensor(coordinator, "tap_water", {})
        water.hass = hass
        assert water.state_attributes["target_temp_low"] == 40
        assert water.state_attributes["target_temp_high"] == 52
        await heat.async_set_temperature(temperature=18)
        coordinator._async_set_data.assert_awaited_once_with(
            thermiaconst.ATTR_HOLDING_COMFORT_WHEEL_SETTING, 18
        )

        socket = Mock()
        socket.is_open.return_value = True
        socket.read_input_registers.return_value = [16, 80, 50, 64]
        with patch.object(thermia_genesis_modbus, "ModbusClient", return_value=socket):
            client = ThermiaModbusClient(hass, "192.0.2.10", 502, "inverter", delay=0)
            registers = (
                thermiaconst.ATTR_INPUT_CONSUMED_ELECTRICAL_ENERGY,
                thermiaconst.ATTR_INPUT_DELIVERED_HEAT_ENERGY,
                thermiaconst.ATTR_INPUT_REPORTED_COP,
                thermiaconst.ATTR_INPUT_ENERGY_FROM_NATURAL_SOURCE,
            )
            result = await client.async_read(registers)
            assert [result[key] for key in registers] == [16, 80, 5.0, 64]
            await client.async_close()
            socket.close.assert_called()
        await hass.async_stop()
        print(
            json.dumps(
                {"core": core_version, "native_climate": "passed", "modbus": "passed"}
            )
        )


if __name__ == "__main__":
    asyncio.run(main())
