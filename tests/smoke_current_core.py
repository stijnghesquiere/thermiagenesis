"""Exercise the native climate API on Core 2026.11 without the older pytest helper.

Run with: python -m tests.smoke_current_core
"""

import asyncio
import json
import tempfile
from types import SimpleNamespace
from types import MappingProxyType
from unittest.mock import AsyncMock
from unittest.mock import Mock
from unittest.mock import patch

import thermia_genesis_modbus
import thermia_genesis_modbus.const as thermiaconst
from homeassistant.const import __version__ as core_version
from homeassistant.config_entries import ConfigEntries
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er

from custom_components.thermiagenesis.climate import ThermiaClimateSensor
from custom_components.thermiagenesis.modbus import ThermiaModbusClient
from custom_components.thermiagenesis.const import DOMAIN
from custom_components.thermiagenesis.entity import async_resolve_device_info
from custom_components.thermiagenesis.entity import LEGACY_DEVICE_IDENTIFIER


async def check_device_migration(hass):
    """Exercise registry reassociation with the actual Core registry classes."""
    hass.config_entries = ConfigEntries(hass, {})
    await hass.config_entries.async_initialize()
    await ar.async_load(hass, load_empty=True)
    dr.async_setup(hass)
    await dr.async_load(hass, load_empty=True)
    await er.async_load(hass, load_empty=True)
    entry = ConfigEntry(
        version=1,
        minor_version=1,
        domain=DOMAIN,
        title="192.0.2.10:502",
        data={"host": "192.0.2.10", "port": 502, "type": "inverter"},
        options={},
        source="user",
        unique_id=None,
        discovery_keys=MappingProxyType({}),
        subentries_data=None,
    )
    with patch.object(
        hass.config_entries, "async_setup", new=AsyncMock(return_value=True)
    ):
        await hass.config_entries.async_add(entry)
    devices = dr.async_get(hass)
    registry = er.async_get(hass)
    area = ar.async_get(hass).async_create("kelder_cv_ruimte")
    original = devices.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, "Calibra Eco 8")},
        name="Calibra Eco 8",
        model="Calibra Eco 8",
        manufacturer="Thermia",
    )
    devices.async_update_device(original.id, area_id=area.id)
    duplicate = devices.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={LEGACY_DEVICE_IDENTIFIER},
        name="Diplomat Inverter Duo",
        manufacturer="Thermia",
    )
    entity = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        "thermiagenesis_input_comfort_mode",
        config_entry=entry,
        device_id=duplicate.id,
        suggested_object_id="calibra_eco_8_comfort",
    )
    registry.async_update_entity(
        entity.entity_id,
        name="Mijn comfortmodus",
        disabled_by=er.RegistryEntryDisabler.USER,
    )
    info = async_resolve_device_info(hass, entry)
    assert info["identifiers"] == {(DOMAIN, "Calibra Eco 8")}
    assert info["name"] == info["model"] == "Calibra Eco 8"
    assert devices.async_get(duplicate.id) is None
    assert devices.async_get(original.id).area_id == area.id
    assert registry.async_get(entity.entity_id).device_id == original.id
    assert registry.async_get(entity.entity_id).name == "Mijn comfortmodus"
    assert (
        registry.async_get(entity.entity_id).disabled_by
        is er.RegistryEntryDisabler.USER
    )
    assert len(dr.async_entries_for_config_entry(devices, entry.entry_id)) == 1


async def main():
    """Check the actual current Core entity interface and the new library."""
    with tempfile.TemporaryDirectory() as config_dir:
        hass = HomeAssistant(config_dir)
        await check_device_migration(hass)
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
                {
                    "core": core_version,
                    "device_migration": "passed",
                    "native_climate": "passed",
                    "modbus": "passed",
                }
            )
        )


if __name__ == "__main__":
    asyncio.run(main())
