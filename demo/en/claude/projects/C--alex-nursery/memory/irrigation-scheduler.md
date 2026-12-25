---
name: irrigation-scheduler
description: How the irrigation scheduler decides: four zones, minimum moisture, recent rain and a minutes cap
metadata:
  node_type: memory
  type: project
---

The scheduler runs on the nursery's Pi ([[pi-in-the-shed]]) and handles **four zones**: greenhouse, outdoor bed, large
pots and seasonal seedlings. Each zone has a moisture sensor ([[irrigation-sensors]]).

**When it waters.** The decision is in `Scheduler.cs:36` (`ShouldWater`):
- if the zone already watered today, no;
- if it rained in the last twelve hours, no;
- if the moisture is below the minimum (35), yes;
- if the sensor is dead, it waters once a day blind, so plants are not lost.

**For how long.** `Scheduler.cs:30` (`CalculateDuration`): two minutes for every point missing to reach 60 moisture,
capped at 45 minutes per slot.

**At what time.** Early, from six, one zone every twenty minutes so the pump does not lose pressure.

The detail, with the thresholds and the reason for each, is in `docs/IRRIGATION.md`. The fixes to this code:
[[fix-double-watering]] and [[fix-daylight-saving]].
