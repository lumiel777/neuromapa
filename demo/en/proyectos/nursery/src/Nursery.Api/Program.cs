using Nursery.Api.Modules;

var builder = WebApplication.CreateBuilder(args);
builder.Services.AddNursery(builder.Configuration);
var app = builder.Build();

PlantsModule.Map(app);
StockModule.Map(app);
SalesModule.Map(app);
IrrigationModule.Map(app);
WebhooksModule.Map(app);
AlertsModule.Map(app);

app.Run();
