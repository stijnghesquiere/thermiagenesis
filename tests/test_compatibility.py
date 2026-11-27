"""Compatibility with entity identities captured from fork.1 before the merge."""

import json
from pathlib import Path
from types import SimpleNamespace

import thermia_genesis_modbus.const as thermiaconst
from awesomeversion import AwesomeVersion
from custom_components.thermiagenesis.binary_sensor import ThermiaBinarySensor
from custom_components.thermiagenesis.climate import ThermiaClimateSensor
from custom_components.thermiagenesis.const import DOMAIN
from custom_components.thermiagenesis.number import ThermiaGenericNumber
from custom_components.thermiagenesis.sensor import ThermiaGenericSensor
from custom_components.thermiagenesis.switch import ThermiaSwitch
from homeassistant.const import CONF_MODEL
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

BASELINE = json.loads(
    (Path(__file__).parent / "fixtures/fork1_entities.json").read_text()
)


def test_release_version_is_newer_than_the_installed_fork():
    manifest = json.loads(
        (
            Path(__file__).parents[1] / "custom_components/thermiagenesis/manifest.json"
        ).read_text()
    )
    assert AwesomeVersion(manifest["version"]) > AwesomeVersion("0.0.13+fork.1")


def test_all_previous_names_and_unique_ids_are_preserved():
    factories = {
        "binary_sensor": ThermiaBinarySensor,
        "climate": ThermiaClimateSensor,
        "number": ThermiaGenericNumber,
        "sensor": ThermiaGenericSensor,
        "switch": ThermiaSwitch,
    }
    coordinator = SimpleNamespace(data={})
    assert len(BASELINE) == 437
    for old in BASELINE:
        entity = factories[old["platform"]](coordinator, old["key"], {})
        assert entity.unique_id == old["unique_id"]
        assert entity.name == old["name"]


async def test_renamed_entities_and_device_survive_update_and_reload(
    hass, pump, connection
):
    entry = MockConfigEntry(domain=DOMAIN, data=connection)
    entry.add_to_hass(hass)
    devices = dr.async_get(hass)
    registry = er.async_get(hass)
    identifier = {(DOMAIN, "Diplomat Inverter Duo")}
    device = devices.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers=identifier,
        name="Diplomat Inverter Duo",
    )
    devices.async_update_device(device.id, name_by_user="Warmtepomp Stijn")
    comfort = registry.async_get_or_create(
        "sensor",
        DOMAIN,
        "thermiagenesis_" + thermiaconst.ATTR_INPUT_COMFORT_MODE,
        config_entry=entry,
        device_id=device.id,
        suggested_object_id="thermia_comfort_stijn",
    )
    registry.async_update_entity(comfort.entity_id, name="Mijn comfortmodus")
    entity_id = comfort.entity_id
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    assert hass.states.get(entity_id).state == "4"
    assert registry.async_get(entity_id).name == "Mijn comfortmodus"
    assert registry.async_get(entity_id).device_id == device.id
    assert devices.async_get(device.id).name_by_user == "Warmtepomp Stijn"
    before = {
        entity.unique_id: entity.entity_id
        for entity in er.async_entries_for_config_entry(registry, entry.entry_id)
    }
    result = await hass.config_entries.options.async_init(entry.entry_id)
    await hass.config_entries.options.async_configure(
        result["flow_id"], user_input={CONF_MODEL: "Calibra Eco 8"}
    )
    await hass.async_block_till_done()
    assert len(devices.devices) == 1
    assert devices.async_get(device.id).identifiers == identifier
    assert devices.async_get(device.id).model == "Calibra Eco 8"
    assert devices.async_get(device.id).name_by_user == "Warmtepomp Stijn"
    assert registry.async_get(entity_id).name == "Mijn comfortmodus"
    after = {
        entity.unique_id: entity.entity_id
        for entity in er.async_entries_for_config_entry(registry, entry.entry_id)
    }
    assert after == before
