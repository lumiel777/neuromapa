# Irrigation scheduler

The scheduler decides, for each of the four zones, whether to water today, for how long and at what time. It lives in
`src/Nursery.Irrigation/Scheduler.cs` and runs on the nursery's Pi.

## Zones

| Order | Zone | Plants | Sensor |
|---|---|---|---|
| 0 | Greenhouse | Seedlings | Capacitive, pin 0 |
| 1 | Outdoor bed | Shrubs and roses | Capacitive, pin 1 |
| 2 | Large pots | Fruit trees and palms | Capacitive, pin 2 |
| 3 | Seasonal | Flowers of the season | Capacitive, pin 3 |

## When it waters (`Scheduler.cs:59`, `ShouldWater`)

1. If the sensor is dead (more than 90 minutes without data), it waters once a day, blind.
2. If the zone already watered today, it does not water. The log is on disk: it survives a power cut.
3. If it rained in the last twelve hours, it does not water.
4. If the moisture is below **35**, it waters.

Why 35? Below that value the greenhouse seedlings start to wilt in summer; Dana measured it with the sensor and a test
pot during a week in July.

## For how long (`Scheduler.cs:30`, `CalculateDuration`)

Two minutes for every point missing to reach **60**, capped at **45 minutes**. The cap exists because the pump
overheats with more than three quarters of an hour in a row.

## At what time

From 6 am, one zone every 20 minutes, in the order of the table. Early, so the water does not evaporate; one at a
time, so the pump does not lose pressure.

## Readings

The readings arrive in `irrigation_readings` and every watering is kept in `irrigation_runs`, with the zone, the time
and the minutes. The sensor calibration is in [SENSOR-GUIDE.md](SENSOR-GUIDE.md).
