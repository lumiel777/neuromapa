# Data model

SQLite database, a single file. Why SQLite: [ADR-001](decisions/ADR-001-sqlite.md).

## Stock

- `stock_plants`: one row per species and pot size. Columns: `id`, `species`, `pot_size`, `quantity`, `minimum`,
  `price`.
- `stock_movements`: every stock change, with `plant_id`, `quantity` (negative if it goes out), `reason` and date. It
  is never deleted: it is the history for the inventory.

## Sales

- `sales`: one row per sale, with channel (counter or web) and state (reserved, sold, cancelled).
- `payments`: one Stripe payment per row; `payment_id` has a unique constraint, so a repeated notice is not
  processed twice.

## Irrigation

- `irrigation_readings`: zone, moisture (0 to 100) and time of each reading.
- `irrigation_runs`: every watering, with zone, start time and minutes. The scheduler reads it to know whether it has
  already watered today.
