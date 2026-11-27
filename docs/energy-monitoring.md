# Energy and COP sensors

After updating and restarting, open the existing Thermia Genesis device and
enable these optional entities:

- Heat Output Power
- Consumed Electrical Power
- Consumed Electrical Energy
- Delivered Heat Energy
- Reported COP
- Energy From Natural Source

The first two are controller-estimated instantaneous power in kW. Their ratio
can be used for an estimated instantaneous COP when electrical power is positive
and the pump is running. Reported COP comes from input register 333 and refers
to the energy figures' reporting period; it is not an instantaneous COP.

Inputs 331-334 are undocumented. Observations reported by JanJoh are consistent
with roughly a day's energy, but do not establish whether the window is rolling
or a previous calendar day. The entities therefore have `measurement` state
class and are not suitable as cumulative sources for the Energy dashboard or a
utility meter. Avoid summing their repeated readings.

For a quick plausibility check, compare Reported COP with Delivered Heat Energy
divided by Consumed Electrical Energy when the latter is greater than zero.
Energy From Natural Source should approximately equal delivered minus consumed
energy. Whole-kWh rounding can cause differences. Compare the controller's
electrical-power estimate against the existing external meter.

These registers are enabled for both existing inverter and mega configurations.
This update retains the map already stored in the configuration entry. A Calibra
does not exactly match either published map, so changing that selection is a
separate configuration decision.

Sources:

- https://github.com/JanJoh/thermiagenesis/blob/master/docs/power-and-energy.md
- https://github.com/JanJoh/thermia-genesis-modbus
- https://github.com/infradom/thermia-genesis-calibra-modbus-hints
