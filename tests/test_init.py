"""Setup, firmware, refresh and unload through the serialized worker."""

from unittest.mock import AsyncMock

import pytest
import thermia_genesis_modbus.const as thermiaconst
from custom_components.thermiagenesis.const import DOMAIN
from homeassistant.config_entries import ConfigEntryState
from homeassistant.helpers.update_coordinator import UpdateFailed
from pytest_homeassistant_custom_component.common import MockConfigEntry


async def test_setup_populates_entities_and_firmware(hass, pump, connection):
    entry = MockConfigEntry(domain=DOMAIN, data=connection)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    coordinator = hass.data[DOMAIN][entry.entry_id]
    assert coordinator.firmware == "17.3.145"
    assert len(pump.requests[0]) == 3
    assert len(pump.requests[-1]) > 3
    assert coordinator.data[thermiaconst.ATTR_INPUT_ROOM_TEMPERATURE_SENSOR] == 21.5
    assert await hass.config_entries.async_unload(entry.entry_id)
    # HA can also invoke the coordinator's registered unload callback.
    pump.async_close.assert_awaited()


async def test_setup_retries_after_connection_failure(hass, pump, connection):
    pump.async_read.side_effect = ConnectionError("Pump offline")
    entry = MockConfigEntry(domain=DOMAIN, data=connection)
    entry.add_to_hass(hass)
    assert not await hass.config_entries.async_setup(entry.entry_id)
    assert entry.state is ConfigEntryState.SETUP_RETRY


async def test_writes_use_the_shared_worker(hass, pump, connection):
    entry = MockConfigEntry(domain=DOMAIN, data=connection)
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    coordinator = hass.data[DOMAIN][entry.entry_id]
    register = thermiaconst.ATTR_HOLDING_COMFORT_WHEEL_SETTING
    await coordinator._async_set_data(register, 19)
    pump.async_write.assert_awaited_once_with(register, 19)
    pump.async_write = AsyncMock(side_effect=ConnectionError("Pump offline"))
    with pytest.raises(UpdateFailed, match="Pump offline"):
        await coordinator._async_set_data(register, 19)
    coordinator.data = {}
    assert coordinator.firmware is None
