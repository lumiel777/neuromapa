namespace Nursery.Api.Modules
{
    public static class AlertsModule
    {
        public static void Map(WebApplication app)
        {
            app.MapGet("/alerts/today", (Notifier notifier) => notifier.SentToday());
        }
    }
}
