using System;
using System.Collections.Generic;
using System.Linq;

namespace Nursery.Irrigation
{
    public sealed class Scheduler
    {
        private const int MinMoisture = 35;
        private const int TargetMoisture = 60;
        private const int MinutesPerPoint = 2;
        private const int MaxMinutes = 45;

        private readonly IReadOnlyList<Zone> zones;
        private readonly INurseryClock clock;
        private readonly IWateringLog log;

        public Scheduler(IReadOnlyList<Zone> zones, INurseryClock clock, IWateringLog log)
        {
            this.zones = zones;
            this.clock = clock;
            this.log = log;
        }

        public IEnumerable<Slot> TodaysSlots()
        {
            return zones.Select(z => new Slot(z, NextStart(z), CalculateDuration(z.LastReading)));
        }

        public int CalculateDuration(Reading reading)
        {
            if (reading == null || reading.Moisture >= TargetMoisture)
            {
                return 0;
            }
            var missing = TargetMoisture - reading.Moisture;
            return Math.Min(MaxMinutes, missing * MinutesPerPoint);
        }

        public DateTime NextStart(Zone zone)
        {
            var today = clock.Now.Date;
            var early = today.AddHours(6).AddMinutes(zone.Order * 20);
            return clock.Now <= early ? early : early.AddDays(1);
        }

        public bool AlreadyWateredToday(Zone zone)
        {
            var last = log.LastWatering(zone.Id);
            return last.HasValue && last.Value.Date == clock.Now.Date;
        }

        public bool RainedWithin(int hours)
        {
            var rain = log.LastRain();
            return rain.HasValue && clock.Now - rain.Value < TimeSpan.FromHours(hours);
        }

        public bool ShouldWater(Zone zone)
        {
            if (zone.SensorDead)
            {
                return !AlreadyWateredToday(zone);
            }
            if (AlreadyWateredToday(zone) || RainedWithin(12))
            {
                return false;
            }
            return zone.LastReading != null && zone.LastReading.Moisture < MinMoisture;
        }

        public void Record(Zone zone, int minutes)
        {
            log.Log(zone.Id, clock.Now, minutes);
        }
    }
}
