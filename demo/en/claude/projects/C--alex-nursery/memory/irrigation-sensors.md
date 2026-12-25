---
name: irrigation-sensors
description: Moisture sensors for the watering: calibration (dry 820, wet 390), odd readings and what to do when one dies
metadata:
  node_type: memory
  type: project
---

Each zone has a capacitive sensor wired to the Pi. `Sensor.cs:27` (`IsDead`) treats a sensor that has sent no data for
more than 90 minutes as dead; the scheduler ([[irrigation-scheduler]]) then switches that zone to blind watering.

**Calibration.** The raw reading goes from 820 (dry, in the air) to 390 (in a glass of water). If a sensor is
replaced, those two points have to be measured again: every sensor comes out a little different. How to wire and
calibrate them, step by step: `docs/SENSOR-GUIDE.md`.

**Odd readings.** A jump of 30 points in one minute is almost always a loose wire, not the soil. The greenhouse sensor
gets wet with the morning dew: its readings before seven are not used.

The sensors are bought from a supplier in Austin: [[sensor-supplier]].
