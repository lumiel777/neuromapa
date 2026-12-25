namespace Nursery.Api.Modules
{
    public static class PlantsModule
    {
        public static void Map(WebApplication app)
        {
            app.MapGet("/plants", (Catalogue catalogue) => catalogue.All());
            app.MapGet("/plants/{id:int}", (int id, Catalogue catalogue) => catalogue.One(id));
        }
    }
}
