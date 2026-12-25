namespace Nursery.Api.Modules
{
    public static class WebhooksModule
    {
        public static void Map(WebApplication app)
        {
            app.MapPost("/webhooks/stripe", (PaymentNotice notice, Payments payments) => payments.Process(notice));
        }
    }
}
