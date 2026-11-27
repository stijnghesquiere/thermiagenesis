"""The native climate API and shared entity refresh path remain intact."""

from types import SimpleNamespace
from unittest.mock import AsyncMock

import thermia_genesis_modbus.const as thermiaconst
from custom_components.thermiagenesis.climate import ThermiaClimateSensor
from custom_components.thermiagenesis.number import ThermiaGenericNumber
from custom_components.thermiagenesis.switch import ThermiaSwitch
from homeassistant.components.climate.const import ATTR_TARGET_TEMP_HIGH
from homeassistant.components.climate.const import ATTR_TARGET_TEMP_LOW
from homeassistant.const import ATTR_TEMPERATURE
from homeassistant.const import UnitOfTemperature


def test_native_temperature_properties_and_missing_room_sensor():
    register = thermiaconst.ATTR_INPUT_ROOM_TEMPERATURE_SENSOR
    coordinator = SimpleNamespace(data={register: 21.5})
    entity = ThermiaClimateSensor(coordinator, "heat", {})
    assert entity.native_current_temperature == 21.5
    assert entity._attr_native_temperature_unit == UnitOfTemperature.CELSIUS
    coordinator.data[register] = 200
    assert entity.native_current_temperature is None
    coordinator.data.clear()
    assert entity.native_current_temperature is None


async def test_manual_refresh_uses_shared_coordinator():
    coordinator = SimpleNamespace(data={}, async_request_refresh=AsyncMock())
    entities = [
        ThermiaClimateSensor(coordinator, "heat", {}),
        ThermiaSwitch(coordinator, thermiaconst.ATTR_COIL_ENABLE_HEAT, {}),
        ThermiaGenericNumber(
            coordinator, thermiaconst.ATTR_HOLDING_COMFORT_WHEEL_SETTING, {}
        ),
    ]
    for entity in entities:
        assert entity.should_poll is False
        await entity.async_update()
    assert coordinator.async_request_refresh.await_count == len(entities)


async def test_climate_writes_follow_existing_registers():
    coordinator = SimpleNamespace(data={}, _async_set_data=AsyncMock())
    heat = ThermiaClimateSensor(coordinator, "heat", {})
    await heat.async_set_temperature(**{ATTR_TEMPERATURE: 19})
    coordinator._async_set_data.assert_awaited_once_with(
        thermiaconst.ATTR_HOLDING_COMFORT_WHEEL_SETTING, 19
    )
    coordinator._async_set_data.reset_mock()
    tap_water = ThermiaClimateSensor(coordinator, "tap_water", {})
    await tap_water.async_set_temperature(
        **{ATTR_TARGET_TEMP_LOW: 40, ATTR_TARGET_TEMP_HIGH: 52}
    )
    assert [call.args for call in coordinator._async_set_data.await_args_list] == [
        (thermiaconst.ATTR_HOLDING_START_TEMPERATURE_TAP_WATER, 40),
        (thermiaconst.ATTR_HOLDING_STOP_TEMPERATURE_TAP_WATER, 52),
    ]
