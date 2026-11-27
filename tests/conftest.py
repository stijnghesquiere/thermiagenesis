"""Fixtures using the real integration with a simulated heat pump."""

from unittest.mock import AsyncMock
from unittest.mock import patch

import pytest
import thermia_genesis_modbus.const as thermiaconst
from homeassistant.const import CONF_HOST
from homeassistant.const import CONF_PORT
from homeassistant.const import CONF_TYPE

pytest_plugins = "pytest_homeassistant_custom_component"

CONNECTION = {CONF_HOST: "192.0.2.10", CONF_PORT: 502, CONF_TYPE: "inverter"}


@pytest.fixture
def connection():
    return dict(CONNECTION)


@pytest.fixture
def pump(enable_custom_integrations):
    """Mock the worker boundary; no test connects to a heat pump."""
    values = {
        thermiaconst.ATTR_INPUT_SOFTWARE_VERSION_MAJOR: 17,
        thermiaconst.ATTR_INPUT_SOFTWARE_VERSION_MINOR: 3,
        thermiaconst.ATTR_INPUT_SOFTWARE_VERSION_MICRO: 145,
        thermiaconst.ATTR_COIL_ENABLE_HEAT: True,
        thermiaconst.ATTR_COIL_ENABLE_TAP_WATER: True,
        thermiaconst.ATTR_INPUT_FIRST_PRIORITISED_DEMAND: "Heat",
        thermiaconst.ATTR_INPUT_ROOM_TEMPERATURE_SENSOR: 21.5,
        thermiaconst.ATTR_INPUT_COMPRESSOR_AVAILABLE_GEARS: 10.0,
        thermiaconst.ATTR_INPUT_COMPRESSOR_CURRENT_GEAR: 4.0,
        thermiaconst.ATTR_INPUT_COMFORT_MODE: 4,
    }

    requests = []

    async def read(registers):
        requests.append(tuple(registers))
        return {register: values.get(register, 0) for register in registers}

    with patch("custom_components.thermiagenesis.ThermiaModbusClient") as client:
        worker = client.return_value
        worker.async_read = AsyncMock(side_effect=read)
        worker.async_write = AsyncMock()
        worker.async_close = AsyncMock()
        worker.values = values
        worker.requests = requests
        with patch(
            "custom_components.thermiagenesis.config_flow.ThermiaModbusClient", client
        ):
            yield worker
