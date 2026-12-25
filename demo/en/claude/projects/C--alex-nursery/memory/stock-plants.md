---
name: stock-plants
description: Plant stock: the stock_plants table, the 3 states of a plant and the low-stock alerts
metadata:
  node_type: memory
  type: project
---

The stock lives in the `stock_plants` table (one row per species and pot size) and every change is kept in
`stock_movements`, with the reason: sale, loss, purchase or inventory adjustment.

A plant goes through 4 states: **growing** (a seedling, not for sale yet), **for sale**, **reserved** (paid on the
website, not collected) and **sold**. Reserved plants do not count as available.

**Deducting.** Every sale goes through `StockRepository.cs:15` (`DeductStock`), which deducts inside a transaction and
only if there is enough. It was not always like that: see [[fix-negative-stock]].

**Alerts.** Each species has its minimum; when the available stock drops below it, an alert is sent ([[sms-alerts]]).
Dana adjusts the minimums from the dashboard.
