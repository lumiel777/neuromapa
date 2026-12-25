# Moisture sensor guide

## Wiring

Each capacitive sensor has three wires: power (3.3 V), ground and signal. The signal goes to a four-channel analogue
converter connected to the Pi; one channel per zone, in the order of [IRRIGATION.md](IRRIGATION.md).

Use shielded cable if the sensor is more than five metres away: with ordinary cable the reading jumps when the pump
starts.

## Calibration

1. With the sensor dry, in the air, note the raw reading (around 820).
2. With the sensor in a glass of water, up to the line, note the reading (around 390).
3. Put those two values in the zone's configuration. The scheduler converts the reading to moisture from 0 to 100.

Every sensor comes out a little different: if one is replaced, calibrate again.

## Symptoms

- Big jumps in one minute: loose or unshielded cable.
- Always 0 or always 100: burnt or disconnected sensor.
- No data for more than 90 minutes: the scheduler treats it as dead and waters that zone blind once a day.
