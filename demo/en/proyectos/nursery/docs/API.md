# Nursery API

All routes return JSON. The dashboard ones need a session; the webhooks are checked with the provider's signature.

| Method | Route | Module | What it does |
|---|---|---|---|
| GET | `/plants` | Plants | Catalogue with price and availability |
| GET | `/plants/{id}` | Plants | One plant, with photos |
| GET | `/stock/{id}` | Stock | Available quantity of a plant |
| GET | `/stock/low` | Stock | Species below their minimum |
| POST | `/sales` | Sales | Charges a sale and reserves the stock |
| GET | `/sales/today` | Sales | Today's sales, for the till |
| GET | `/irrigation/slots` | Irrigation | Today's slots, with minutes per zone |
| POST | `/irrigation/readings` | Irrigation | Readings from the Pi |
| POST | `/webhooks/stripe` | Webhooks | Payment notices from Stripe |
| GET | `/alerts/today` | Alerts | Text messages sent today |

Each module is a file in `src/Nursery.Api/Modules`. The path of a sale, step by step, is in
[ARCHITECTURE.md](ARCHITECTURE.md).
