# Thermia Genesis 0.0.15

Fixes the device migration regression introduced in 0.0.14. That version assumed
all installations used `Diplomat Inverter Duo` as their device identifier. A
manual installation using `Calibra Eco 8` or another identifier could therefore
acquire a second device, with its entities moved away from the original device.

## Repair

- Resolves the existing device from the current config entry before setting up
  any entity platform. Existing identifiers and the original device ID are reused.
- Retains the original device name, model and room assignment when no explicit
  model option overrides the model.
- Moves this integration's existing entities from the erroneous duplicate back
  to the original device, including disabled entities. Entity IDs, custom names,
  visibility settings and enabled/disabled settings remain unchanged.
- Removes the now-empty `Diplomat Inverter Duo` duplicate only when it has no
  remaining entity references, no child devices, and belongs only to this config
  entry. Unrelated config entries and unrelated entities are left in place.
- Fresh installations use an identity based on their config entry, with the
  configured model or a neutral `Thermia Heat Pump` name.
- Does not guess between multiple possible original device records.

Update through HACS and restart Home Assistant. Keep the original Calibra device
and the current integration entry in place: the repair reuses them automatically.
There is no manual registry-file edit or integration recreation.

All Modbus, COP/energy and climate changes from 0.0.14 remain in place.
Regression tests now reproduce the 0.0.14 two-device case using the real Home
Assistant registries and all of the integration's registered entity platforms.
They verify custom entity IDs/names, room assignment, disabled entities and a
second reload. An additional smoke check covers the migration on Core 2026.11.3.

---

# Thermia Genesis 0.0.14

Adds JanJoh's Genesis register and sensor improvements while retaining this
fork's serialized Modbus worker, native climate temperature API, and shared
30-second refresh.

## Added

Nine optional, read-only sensors, disabled by default:

| Register    | Sensor                           |
| ----------- | -------------------------------- |
| Input 30    | Calculated Heat Demand           |
| Input 157   | Heat Output Power (kW)           |
| Input 158   | Consumed Electrical Power (kW)   |
| Input 331   | Consumed Electrical Energy (kWh) |
| Input 332   | Delivered Heat Energy (kWh)      |
| Input 333   | Reported COP                     |
| Input 334   | Energy From Natural Source (kWh) |
| Holding 124 | Power Consumption Control Mode   |
| Holding 125 | Input Power Limit (kW)           |

The energy registers are undocumented controller estimates. Their reporting
period is not established; they are exposed as measurements, not accumulating
totals. No DHW or annual COP register guesses are included.

## Improvements

- Uses `thermia-genesis-modbus==1.1.0` with its expanded register ranges,
  corrected pool-temperature scaling, and handling of refused register blocks.
- Corrects sensor units and statistics metadata. Existing demand text is
  exposed as enum states without changing the text values.
- Gear limits follow the compressor's reported number of gears. Gear-shift
  delays accept 0-1800 seconds; heating-season stop accepts 5-25 degrees C.
- Correctly reports the pump firmware and refreshes enabled entities during
  setup instead of waiting for the next poll.
- Adds an optional model field, without changing the device identifier or name.
- Handles the room-temperature placeholder when no room sensor is fitted.

## Preserved from fork.1

- All 437 existing platform definitions retain their names and unique IDs.
- Custom entity IDs, entity names, device names and the existing config entry
  remain in use. Install by updating the code and restarting Home Assistant.
- Comfort Mode remains numeric. Gear readings retain their existing decimal
  format. No automatic change from the configured inverter/mega register map.
- Modbus reads, writes, connection setup and the config-flow probe all run off
  the Home Assistant event loop. The operation lock remains held until a
  cancelled worker has finished and closed its socket.
- Native climate temperature properties and the compatibility path for the
  previous climate API remain in place. Manual climate/switch/number refreshes
  use the shared coordinator; number entities do not poll independently.

## Requirements and validation

Home Assistant 2026.10 or newer. Home Assistant installs the pinned Python
dependency on restart; no additional YAML or Modbus integration is required.

Regression tests cover entity-name/identity compatibility, preservation of
registry customizations on setup and model changes, numeric-state compatibility,
startup/unload behavior, native climate properties, worker cancellation and
serialization, register decoding/scaling, and refused optional register blocks.
The simulated transport makes no connection to the physical heat pump.

Validation: 38 regression tests passed on Core 2026.10.4 (92.89% coverage), plus a
separate native-climate state and Modbus-decoding smoke check passed on Core
2026.11.3. The pinned pytest helper currently targets Core 2026.10.4; the smoke
check exercises the newer Core without that helper.

## Credits

Integration changes adapted from JanJoh/thermiagenesis commit
`406978e83f700d78d23e5e139c346ad5c24d40c8` (integration 1.1.1), retaining the
original CJNE MIT license. Fork base:
`b5570fb399923bfad7085dd2d85d4e8feb330960`.
