# Nursery system architecture

## The three pieces

| Project | Where it runs | What it does |
|---|---|---|
| `src/Nursery.Api` | VPS | API for the website, Dana's dashboard and the webhooks |
| `src/Nursery.Irrigation` | Raspberry Pi at the nursery | Irrigation scheduler and sensor reading |
| `src/Nursery.Data` | Both | Access to the SQLite database |

Watering runs at the nursery and not on the VPS on purpose: if the internet drops, the plants still have to be watered
(see [ADR-002](decisions/ADR-002-raspberry.md)).

## The path of a website sale

1. The customer pays: `POST /sales` calls `Till.Charge`, which reserves the plant with
   `StockRepository.DeductStock` (deducts only if there is enough, in a transaction).
2. The API creates the payment session and the customer goes to Stripe's checkout.
3. Stripe notifies `POST /webhooks/stripe`. The payment is processed only once, by its id.
4. With the payment approved, the reservation becomes sold and a movement is left in `stock_movements`.

Each endpoint is in [API.md](API.md) and each table in [DATA-MODEL.md](DATA-MODEL.md).

## Watering, in one line

The Pi reads the sensors every five minutes, sends the readings to the API (`POST /irrigation/readings`) and decides
by itself when to water each zone. The full algorithm: [IRRIGATION.md](IRRIGATION.md).
