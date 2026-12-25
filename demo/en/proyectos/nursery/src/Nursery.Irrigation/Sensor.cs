using System;

namespace Nursery.Irrigation
{
    public sealed class Sensor
    {
        private const int DryReading = 820;
        private const int WetReading = 390;
        private const int MinutesWithoutData = 90;

        public int Pin { get; }
        public DateTime? LastSample { get; private set; }

        public Sensor(int pin)
        {
            Pin = pin;
        }

        public Reading Convert(int raw, DateTime when)
        {
            LastSample = when;
            var range = DryReading - WetReading;
            var moisture = (DryReading - raw) * 100 / range;
            return new Reading(Math.Clamp(moisture, 0, 100), when);
        }

        public bool IsDead(DateTime now)
        {
            return !LastSample.HasValue || now - LastSample.Value > TimeSpan.FromMinutes(MinutesWithoutData);
        }
    }
}
