"""Preserve model-based manual devices and repair the 0.0.14 duplicate."""

from unittest.mock import patch

import pytest
import thermia_genesis_modbus.const as thermiaconst
from homeassistant.exceptions import ConfigEntryError
from homeassistant.const import CONF_MODEL
from homeassistant.helpers import area_registry as ar
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

from custom_components.thermiagenesis.const import DOMAIN
from custom_components.thermiagenesis.entity import async_resolve_device_info
from custom_components.thermiagenesis.entity import LEGACY_DEVICE_IDENTIFIER


def existing_calibra(hass, entry, identifier="Calibra Eco 8"):
    devices = dr.async_get(hass)
    area = ar.async_get(hass).async_create("kelder_cv_ruimte")
    device = devices.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={(DOMAIN, identifier)},
        name="Calibra Eco 8",
        manufacturer="Thermia",
        model="Calibra Eco 8",
    )
    return devices.async_update_device(device.id, area_id=area.id)


@pytest.mark.parametrize("identifier", ["Calibra Eco 8", "my-custom-heatpump-id"])
async def test_single_manual_device_is_reused(hass, pump, connection, identifier):
    entry = MockConfigEntry(domain=DOMAIN, data=connection)
    entry.add_to_hass(hass)
    original = existing_calibra(hass, entry, identifier)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    devices = dr.async_get(hass)
    owned = dr.async_entries_for_config_entry(devices, entry.entry_id)
    assert len(owned) == 1
    assert owned[0].id == original.id
    assert owned[0].identifiers == original.identifiers
    assert owned[0].name == "Calibra Eco 8"
    assert owned[0].model == "Calibra Eco 8"
    assert owned[0].area_id == original.area_id
    assert all(
        entity.device_id == original.id
        for entity in er.async_entries_for_config_entry(
            er.async_get(hass), entry.entry_id
        )
    )


async def test_repairs_0_0_14_duplicate_and_all_entity_links(hass, pump, connection):
    """Recreate the screenshot, with every platform already moved to the duplicate."""
    entry = MockConfigEntry(domain=DOMAIN, data=connection)
    entry.add_to_hass(hass)
    original = existing_calibra(hass, entry)
    devices = dr.async_get(hass)
    registry = er.async_get(hass)
    # Simulate the hard-coded identity that version 0.0.14 supplied to all
    # platforms. This populates the registry exactly as an actual setup does.
    with patch(
        "custom_components.thermiagenesis.async_resolve_device_info",
        return_value={
            "identifiers": {LEGACY_DEVICE_IDENTIFIER},
            "name": "Diplomat Inverter Duo",
            "manufacturer": "Thermia",
            "model": None,
        },
    ):
        assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    owned = dr.async_entries_for_config_entry(devices, entry.entry_id)
    assert len(owned) == 2
    duplicate = next(device for device in owned if device.id != original.id)
    entries = er.async_entries_for_config_entry(registry, entry.entry_id)
    assert len(entries) > 300
    assert all(entity.device_id == duplicate.id for entity in entries)
    assert any(entity.disabled_by is not None for entity in entries)
    custom = next(
        entity
        for entity in entries
        if entity.unique_id == "thermiagenesis_" + thermiaconst.ATTR_INPUT_COMFORT_MODE
    )
    registry.async_update_entity(
        custom.entity_id,
        new_entity_id="sensor.calibra_eco_8_comfort_stijn",
        name="Mijn comfortmodus",
        hidden_by=er.RegistryEntryHider.USER,
        disabled_by=er.RegistryEntryDisabler.USER,
    )
    before = {
        entity.unique_id: (
            entity.entity_id,
            entity.name,
            entity.disabled_by,
            entity.hidden_by,
        )
        for entity in er.async_entries_for_config_entry(registry, entry.entry_id)
    }
    assert await hass.config_entries.async_unload(entry.entry_id)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    owned = dr.async_entries_for_config_entry(devices, entry.entry_id)
    assert [device.id for device in owned] == [original.id]
    assert devices.async_get(duplicate.id) is None
    restored = devices.async_get(original.id)
    assert restored.name == "Calibra Eco 8"
    assert restored.model == "Calibra Eco 8"
    assert restored.area_id == original.area_id
    after_entries = er.async_entries_for_config_entry(registry, entry.entry_id)
    assert all(entity.device_id == original.id for entity in after_entries)
    after = {
        entity.unique_id: (
            entity.entity_id,
            entity.name,
            entity.disabled_by,
            entity.hidden_by,
        )
        for entity in after_entries
    }
    assert after == before
    # A further reload does not recreate the duplicate or move identities.
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert [
        device.id
        for device in dr.async_entries_for_config_entry(devices, entry.entry_id)
    ] == [original.id]


async def test_unrelated_entities_on_duplicate_are_not_removed(hass, connection):
    entry = MockConfigEntry(domain=DOMAIN, data=connection)
    entry.add_to_hass(hass)
    original = existing_calibra(hass, entry)
    devices = dr.async_get(hass)
    duplicate = devices.async_get_or_create(
        config_entry_id=entry.entry_id,
        identifiers={LEGACY_DEVICE_IDENTIFIER},
        name="Diplomat Inverter Duo",
    )
    registry = er.async_get(hass)
    another_entry = MockConfigEntry(domain="test", data={})
    another_entry.add_to_hass(hass)
    unrelated = registry.async_get_or_create(
        "sensor",
        "test",
        "unrelated_sensor",
        config_entry=another_entry,
        device_id=duplicate.id,
    )
    info = async_resolve_device_info(hass, entry)
    assert info["identifiers"] == original.identifiers
    assert registry.async_get(unrelated.entity_id).device_id == duplicate.id
    assert devices.async_get(duplicate.id) is not None


async def test_device_from_another_config_entry_is_untouched(hass, pump, connection):
    other = MockConfigEntry(domain=DOMAIN, data={**connection, "host": "192.0.2.11"})
    other.add_to_hass(hass)
    foreign = existing_calibra(hass, other)
    entry = MockConfigEntry(domain=DOMAIN, data=connection)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    devices = dr.async_get(hass)
    own = dr.async_entries_for_config_entry(devices, entry.entry_id)
    assert len(own) == 1
    assert own[0].id != foreign.id
    assert own[0].name == "Thermia Heat Pump"
    assert own[0].identifiers == {(DOMAIN, entry.entry_id)}
    assert (
        dr.async_entries_for_config_entry(devices, other.entry_id)[0].id == foreign.id
    )


async def test_ambiguous_original_devices_are_not_guessed(hass, connection):
    entry = MockConfigEntry(domain=DOMAIN, data=connection)
    entry.add_to_hass(hass)
    devices = dr.async_get(hass)
    for identifier in ["custom-one", "custom-two"]:
        devices.async_get_or_create(
            config_entry_id=entry.entry_id,
            identifiers={(DOMAIN, identifier)},
            name=identifier,
        )
    before = [
        device.id
        for device in dr.async_entries_for_config_entry(devices, entry.entry_id)
    ]
    with pytest.raises(ConfigEntryError, match="unambiguously"):
        async_resolve_device_info(hass, entry)
    assert [
        device.id
        for device in dr.async_entries_for_config_entry(devices, entry.entry_id)
    ] == before


@pytest.mark.parametrize("model", ["Atlas 16", ""])
async def test_explicit_model_option_changes_only_metadata(hass, connection, model):
    entry = MockConfigEntry(domain=DOMAIN, data=connection, options={CONF_MODEL: model})
    entry.add_to_hass(hass)
    original = existing_calibra(hass, entry)
    info = async_resolve_device_info(hass, entry)
    assert info["identifiers"] == original.identifiers
    assert info["name"] == original.name
    assert info["model"] == (model or None)
