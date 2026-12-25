using Nursery.Data;

namespace Nursery.Api.Modules
{
    public static class StockModule
    {
        public static void Map(WebApplication app)
        {
            app.MapGet("/stock/{id:int}", (int id, StockRepository stock) => stock.StockOf(id));
            app.MapGet("/stock/low", (StockAlerts alerts) => alerts.Pending());
        }
    }
}
