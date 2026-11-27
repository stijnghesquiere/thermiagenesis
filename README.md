# Thermia Genesis

[![Upstream release][releases-shield]][releases]
[![GitHub Activity][commits-shield]][commits]
[![License][license-shield]](LICENSE)

[![pre-commit][pre-commit-shield]][pre-commit]
[![Black][black-shield]][black]

[![hacs][hacsbadge]][hacs]
[![Project Maintenance][maintenance-shield]][user_profile]
[![BuyMeCoffee][buymecoffeebadge]][buymecoffee]

[![Discord][discord-shield]][discord]
[![Community Forum][forum-shield]][forum]

This custom integration connects Thermia Diplomat Inverter, Mega, and Calibra Eco series
heat pumps to [Home Assistant](https://www.home-assistant.io/) over Modbus TCP.

For Calibra Eco, select `inverter` as the heat pump model during setup.

The integration defines more than 300 entities. Availability depends on the model
and firmware, and most entities are disabled by default.

**This component will set up the following platforms.**

| Platform        | Description                                 |
| --------------- | ------------------------------------------- |
| `binary_sensor` | Show something `True` or `False`.           |
| `climate`       | View and adjust temperature settings.       |
| `number`        | View and adjust numeric heat pump settings. |
| `sensor`        | Show info from Thermia Genesis API.         |
| `switch`        | Switch something `True` or `False`.         |

## Changes in this fork

Version **0.0.15** brings in improvements from
[JanJoh/thermiagenesis](https://github.com/JanJoh/thermiagenesis), while keeping
this fork's Modbus communication and Home Assistant compatibility fixes.

- Nine optional read-only sensors include estimated thermal/electrical power,
  energy figures and reported COP. All nine start disabled.
- Uses the maintained `thermia-genesis-modbus==1.1.0` register library.
- Reuses existing manual-installation device identifiers and repairs the duplicate
  device association introduced in 0.0.14.
- Keeps existing entity names, unique IDs, device identity and numeric Comfort
  Mode states. Existing gear readings keep their decimal representation.
- Modbus reads, writes, connection handling, and the setup probe run off the Home
  Assistant event loop. Each client handles one complete operation at a time,
  including socket cleanup after cancellation.
- Number entities use the shared 30-second refresh. Climate and switch entities
  also use the shared coordinator for manual refreshes.
- Climate entities use the native temperature API introduced in Home Assistant
  Core 2026.11, with the earlier API retained for Core 2026.10.
- Includes corrected units/statistics, register-range fixes, dynamic gear limits,
  better control ranges, firmware reporting and an optional model field.

Requires Home Assistant **2026.10 or newer**. See
[release notes](RELEASE_NOTES.md) and [energy monitoring](docs/energy-monitoring.md).

### Updating an existing installation

Download this fork's new release through HACS and restart Home Assistant.
Retain the existing entry under Settings -> Devices & Services. Your stored
connection, configured register map, entity IDs and custom names remain in use.
No additional YAML or second Modbus integration is required.

Enable the optional energy/power/COP entities on the existing device after the
restart. Their energy reporting period is unconfirmed; they are measurements,
not cumulative totals for the Energy dashboard.

## Installation

1. Using the tool of choice open the directory (folder) for your HA configuration (where you find `configuration.yaml`).
2. If you do not have a `custom_components` directory (folder) there, you need to create it.
3. In the `custom_components` directory (folder) create a new folder called `thermiagenesis`.
4. Download _all_ the files from the `custom_components/thermiagenesis/` directory (folder) in this repository.
5. Place the files you downloaded in the new directory (folder) you created.
6. Restart Home Assistant
7. In the HA UI go to "Configuration" -> "Integrations" click "+" and search for "Thermia Genesis"

Using your HA configuration directory (folder) as a starting point you should now also have this:

```text
custom_components/thermiagenesis/translations/en.json
custom_components/thermiagenesis/__init__.py
custom_components/thermiagenesis/binary_sensor.py
custom_components/thermiagenesis/climate.py
custom_components/thermiagenesis/config_flow.py
custom_components/thermiagenesis/const.py
custom_components/thermiagenesis/entity.py
custom_components/thermiagenesis/manifest.json
custom_components/thermiagenesis/modbus.py
custom_components/thermiagenesis/number.py
custom_components/thermiagenesis/sensor.py
custom_components/thermiagenesis/strings.json
custom_components/thermiagenesis/switch.py
```

## Configuration is done in the UI

<!---->

## Contributions are welcome!

If you want to contribute to this please read the [Contribution guidelines](CONTRIBUTING.md)

## Credits

This project was generated from [@oncleben31](https://github.com/oncleben31)'s [Home Assistant Custom Component Cookiecutter](https://github.com/oncleben31/cookiecutter-homeassistant-custom-component) template.

Code template was mainly taken from [@Ludeeus](https://github.com/ludeeus)'s [integration_blueprint][integration_blueprint] template

---

[integration_blueprint]: https://github.com/custom-components/integration_blueprint
[black]: https://github.com/psf/black
[black-shield]: https://img.shields.io/badge/code%20style-black-000000.svg?style=for-the-badge
[buymecoffee]: https://www.buymeacoffee.com/cjne
[buymecoffeebadge]: https://img.shields.io/badge/buy%20me%20a%20coffee-donate-yellow.svg?style=for-the-badge
[commits-shield]: https://img.shields.io/github/commit-activity/y/cjne/thermiagenesis.svg?style=for-the-badge
[commits]: https://github.com/cjne/thermiagenesis/commits/main
[hacs]: https://hacs.xyz
[hacsbadge]: https://img.shields.io/badge/HACS-Custom-orange.svg?style=for-the-badge
[discord]: https://discord.gg/Qa5fW2R
[discord-shield]: https://img.shields.io/discord/330944238910963714.svg?style=for-the-badge
[exampleimg]: example.png
[forum-shield]: https://img.shields.io/badge/community-forum-brightgreen.svg?style=for-the-badge
[forum]: https://community.home-assistant.io/
[license-shield]: https://img.shields.io/github/license/cjne/thermiagenesis.svg?style=for-the-badge
[maintenance-shield]: https://img.shields.io/badge/maintainer-%40cjne-blue.svg?style=for-the-badge
[pre-commit]: https://github.com/pre-commit/pre-commit
[pre-commit-shield]: https://img.shields.io/badge/pre--commit-enabled-brightgreen?style=for-the-badge
[releases-shield]: https://img.shields.io/github/release/cjne/thermiagenesis.svg?label=upstream%20release&style=for-the-badge
[releases]: https://github.com/cjne/thermiagenesis/releases
[user_profile]: https://github.com/cjne
