"""The ThermiaGenesis component."""

import logging
from datetime import timedelta

from homeassistant.config_entries import ConfigEntry
from homeassistant.const import CONF_HOST
from homeassistant.const import CONF_PORT
from homeassistant.const import CONF_TYPE
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator
from homeassistant.helpers.update_coordinator import UpdateFailed
from thermia_genesis_modbus.const import ATTR_INPUT_SOFTWARE_VERSION_MAJOR
from thermia_genesis_modbus.const import ATTR_INPUT_SOFTWARE_VERSION_MICRO
from thermia_genesis_modbus.const import ATTR_INPUT_SOFTWARE_VERSION_MINOR

from .const import DOMAIN
from .entity import async_resolve_device_info
from .modbus import ThermiaModbusClient

PLATFORMS = ["sensor", "binary_sensor", "climate", "switch", "number"]

SCAN_INTERVAL = timedelta(seconds=30)
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

_LOGGER = logging.getLogger(__name__)


async def async_setup(hass: HomeAssistant, config: ConfigType):
    """Set up the ThermiaGenesis component."""
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry):
    """Set up ThermiaGenesis from a config entry."""
    host = entry.data[CONF_HOST]
    port = entry.data[CONF_PORT]
    kind = entry.data[CONF_TYPE]

    coordinator = ThermiaGenesisDataUpdateCoordinator(
        hass, entry, host=host, port=port, kind=kind
    )
    coordinator.registerAttribute(
        [
            ATTR_INPUT_SOFTWARE_VERSION_MAJOR,
            ATTR_INPUT_SOFTWARE_VERSION_MINOR,
            ATTR_INPUT_SOFTWARE_VERSION_MICRO,
        ]
    )
    await coordinator.async_config_entry_first_refresh()
    coordinator.device_info = async_resolve_device_info(hass, entry)

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)

    # Entity setup registers the enabled entities' inputs. Populate those now,
    # instead of leaving them unknown until the next 30-second update.
    await coordinator.async_refresh()
    entry.async_on_unload(entry.add_update_listener(_async_reload_on_update))

    return True


async def _async_reload_on_update(hass: HomeAssistant, entry: ConfigEntry):
    """Apply an optional model change without replacing the config entry."""
    await hass.config_entries.async_reload(entry.entry_id)


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry):
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        coordinator = hass.data[DOMAIN][entry.entry_id]
        # Drain any in-flight operation before a reload can open a new socket.
        await coordinator.async_shutdown()
        del hass.data[DOMAIN][entry.entry_id]

    return unload_ok


class ThermiaGenesisDataUpdateCoordinator(DataUpdateCoordinator):
    """Class to manage fetching ThermiaGenesis data from the heat pump."""

    def __init__(self, hass, entry, host, port, kind):
        """Initialize."""
        self._modbus = ThermiaModbusClient(hass, host, port, kind, delay=0.05)
        self.kind = kind
        self.attributes = {}

        super().__init__(
            hass,
            _LOGGER,
            config_entry=entry,
            name=DOMAIN,
            update_interval=SCAN_INTERVAL,
        )

    async def _async_update_data(self):
        """Update data via library."""
        try:
            data = await self._modbus.async_read(self.attributes)
        except OSError as error:
            raise UpdateFailed(str(error)) from error
        _LOGGER.debug("Heat pump data: %s", data)
        return data

    async def _async_set_data(self, register, value):
        """Set data via library."""
        try:
            await self._modbus.async_write(register, value)
        except OSError as error:
            raise UpdateFailed(str(error)) from error

    async def async_shutdown(self):
        """Stop refreshing and wait for active Modbus I/O."""
        await super().async_shutdown()
        await self._modbus.async_close()

    @property
    def firmware(self):
        """Return the firmware from the current register values."""
        data = self.data or {}
        registers = (
            ATTR_INPUT_SOFTWARE_VERSION_MAJOR,
            ATTR_INPUT_SOFTWARE_VERSION_MINOR,
            ATTR_INPUT_SOFTWARE_VERSION_MICRO,
        )
        values = [data.get(register) for register in registers]
        if any(value is None for value in values):
            return None
        return ".".join(str(value) for value in values)

    def registerAttribute(self, attribute):
        if type(attribute) is list:
            for name in attribute:
                _LOGGER.info(f"Register attribute for update: {name}")
                self.attributes[name] = True
        else:
            _LOGGER.info(f"Register attribute for update: {attribute}")
            self.attributes[attribute] = True
