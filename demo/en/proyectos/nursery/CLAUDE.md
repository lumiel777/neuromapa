# nursery — instructions for Claude

System for Fernhill Nursery: plant stock, website sales with Stripe, text alerts and the irrigation scheduler that
runs on a Raspberry Pi at the nursery. The context (client, rules, fixes) is in the memory.

## How it is built
- `src/Nursery.Api`: the API (ASP.NET Core, minimal API). The API has **5 modules**, one per file in
  `src/Nursery.Api/Modules`: plants, stock, sales, irrigation and webhooks.
- `src/Nursery.Irrigation`: the irrigation scheduler and the sensors. It runs on the Pi, not on the VPS.
- `src/Nursery.Data`: database access (SQLite).

## Commands
- Build: `dotnet build`. Tests: `dotnet test`.
- Run the API locally: `dotnet run --project src/Nursery.Api`.

## Rules
- Nothing against the production database without a backup first and Alex's OK.
- Watering is tried first on the outdoor bed; the greenhouse goes last.
- Credentials (Stripe, SMS, VPN): in environment variables. Never in the repo or in notes.

## Documents
- [Architecture](docs/ARCHITECTURE.md) — layers, folders and the path of a sale.
- [Irrigation](docs/IRRIGATION.md) — the scheduler's algorithm, with the thresholds and the reason for each.
- [API](docs/API.md) — every endpoint, what it takes and what it returns.
- [Data model](docs/DATA-MODEL.md) — tables and relations.
- [Deploy](docs/DEPLOY.md) — the API's VPS and the irrigation Pi.
- [Sensor guide](docs/SENSOR-GUIDE.md) — wiring and calibration.
- [Dashboard manual for Dana](docs/DANA-MANUAL.md) — how the owner uses the dashboard.
- Decisions: [SQLite](docs/decisions/ADR-001-sqlite.md), [Raspberry Pi](docs/decisions/ADR-002-raspberry.md),
  [Stripe](docs/decisions/ADR-003-stripe.md).
- [Initial plan](docs/old/INITIAL-PLAN.md) — the one from 2025, to see where we come from.
