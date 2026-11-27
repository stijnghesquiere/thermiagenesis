"""ThermiaGenesisEntity class"""

import logging

from homeassistant.const import CONF_MODEL
from homeassistant.exceptions import ConfigEntryError
from homeassistant.helpers import device_registry as dr
from homeassistant.helpers import entity_registry as er
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import ATTR_MANUFACTURER
from .const import DOMAIN

# Older manual installations used different model names as device identifiers.
# This value is only used to recognize the duplicate created by version 0.0.14.
LEGACY_DEVICE_IDENTIFIER = (DOMAIN, "Diplomat Inverter Duo")
DEFAULT_DEVICE_NAME = "Thermia Heat Pump"

_LOGGER: logging.Logger = logging.getLogger(__package__)


def configured_model(config_entry):
    """Return the model the user entered, or None if there is none.

    Setup stores it in the entry's data, the options flow in its options; the
    options win, so an emptied field there clears a model given at setup.
    """
    options = getattr(config_entry, "options", None) or {}
    data = getattr(config_entry, "data", None) or {}
    model = options[CONF_MODEL] if CONF_MODEL in options else data.get(CONF_MODEL)
    return (model or "").strip() or None


def async_resolve_device_info(hass, config_entry):
    """Reuse this entry's original device and repair the 0.0.14 duplicate.

    Device identifiers come from the installed registry, not an assumed model.
    This also works when a manual installation changed the original identifier
    to e.g. "Calibra Eco 8" before moving to this fork.
    """
    devices = dr.async_get(hass)
    candidates = dr.async_entries_for_config_entry(devices, config_entry.entry_id)
    model = configured_model(config_entry)
    model_overridden = (
        CONF_MODEL in config_entry.options or CONF_MODEL in config_entry.data
    )
    if not candidates:
        return {
            "identifiers": {(DOMAIN, config_entry.entry_id)},
            "name": model or DEFAULT_DEVICE_NAME,
            "manufacturer": ATTR_MANUFACTURER,
            "model": model,
        }

    if len(candidates) == 1:
        target = candidates[0]
    else:
        original = [
            device
            for device in candidates
            if LEGACY_DEVICE_IDENTIFIER not in device.identifiers
        ]
        if len(original) != 1:
            raise ConfigEntryError(
                "Multiple Thermia device records exist and the original device "
                "cannot be identified unambiguously"
            )
        target = original[0]

    entities = er.async_get(hass)
    for duplicate in candidates:
        if duplicate.id == target.id or duplicate.identifiers != {
            LEGACY_DEVICE_IDENTIFIER
        }:
            continue
        for entity in er.async_entries_for_config_entry(
            entities, config_entry.entry_id
        ):
            if entity.platform == DOMAIN and entity.device_id == duplicate.id:
                # Change only the device association, retaining all entity
                # identities, names, settings, areas and history keys.
                entities.async_update_entity(entity.entity_id, device_id=target.id)
        remaining = er.async_entries_for_device(
            entities, duplicate.id, include_disabled_entities=True
        )
        children = dr.async_entries_for_parent_device(devices, duplicate.id)
        # Core 2026.11 exposes a single owner on its scoped device records;
        # older Core versions store the owning config entries as a set.
        owner = getattr(duplicate, "config_entry_id", None)
        only_this_entry = (
            owner == config_entry.entry_id
            if owner is not None
            else duplicate.config_entries == {config_entry.entry_id}
        )
        if not remaining and not children and only_this_entry:
            devices.async_remove_device(duplicate.id)
            _LOGGER.info("Removed empty duplicate Thermia device %s", duplicate.id)

    # Keep the original model and name when the options do not override them.
    # A sole anonymous device created by 0.0.14 gets a neutral default name.
    name = target.name
    if (
        target.identifiers == {LEGACY_DEVICE_IDENTIFIER}
        and name == LEGACY_DEVICE_IDENTIFIER[1]
        and target.model is None
    ):
        name = model or DEFAULT_DEVICE_NAME
    info = {
        "name": name or model or DEFAULT_DEVICE_NAME,
        "manufacturer": target.manufacturer or ATTR_MANUFACTURER,
        "model": model if model_overridden else target.model,
    }
    if target.identifiers:
        info["identifiers"] = set(target.identifiers)
    if target.connections:
        info["connections"] = set(target.connections)
    return info


def build_device_info(coordinator, config_entry):
    """Return the resolved device identity shared by all entity platforms."""
    return {**coordinator.device_info, "sw_version": coordinator.firmware}


class ThermiaGenesisEntity(CoordinatorEntity):
    def __init__(self, coordinator, config_entry, kind, meta=None):
        super().__init__(coordinator)
        self.coordinator = coordinator
        self.config_entry = config_entry
        if meta is None:
            self.meta = {"attrs": {}}
        else:
            self.meta = meta
            if self.meta.get("category", None) is not None:
                self.meta["category"] = EntityCategory(self.meta["category"])

    @property
    def device_info(self):
        return build_device_info(self.coordinator, self.config_entry)

    @property
    def entity_category(self):
        return self.meta.get("category", None)

    @property
    def extra_state_attributes(self):
        """Return the state attributes."""
        attrs = {
            "integration": DOMAIN,
        }
        return {**attrs, **self.meta["attrs"]}


class HeatpumpEntity(CoordinatorEntity):
    def __init__(self, coordinator, config_entry, kind, meta=None):
        super().__init__(coordinator)
        self.config_entry = config_entry
        self.coordinator = coordinator
        if meta is None:
            self.meta = {"attrs": {}}
        else:
            self.meta = meta
        if meta is not None:
            if self.meta.get("category", None) is not None:
                self.meta["category"] = EntityCategory(self.meta["category"])

    @property
    def device_info(self):
        return build_device_info(self.coordinator, self.config_entry)

    @property
    def extra_state_attributes(self):
        """Return the state attributes."""
        attrs = {
            "integration": DOMAIN,
        }
        return {**attrs, **self.meta["attrs"]}

    @property
    def entity_category(self):
        return self.meta.get("category", None)
