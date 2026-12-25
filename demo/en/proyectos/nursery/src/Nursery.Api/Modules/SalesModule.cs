namespace Nursery.Api.Modules
{
    public static class SalesModule
    {
        public static void Map(WebApplication app)
        {
            app.MapPost("/sales", (NewSale sale, Till till) => till.Charge(sale));
            app.MapGet("/sales/today", (Till till) => till.Today());
        }
    }
}
