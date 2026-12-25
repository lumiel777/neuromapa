using Nursery.Irrigation;

namespace Nursery.Api.Modules
{
    public static class IrrigationModule
    {
        public static void Map(WebApplication app)
        {
            app.MapGet("/irrigation/slots", (Scheduler scheduler) => scheduler.TodaysSlots());
            app.MapPost("/irrigation/readings", (RawReading reading, Receiver receiver) => receiver.Save(reading));
        }
    }
}
