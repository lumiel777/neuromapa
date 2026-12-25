# Nursery memory

Memory for chats that start in `proyectos/nursery`. trailbot's memory is a different folder.

## Alex and how to work
- [About Alex](about-alex.md) — freelance developer in Portland; short answers with file and line; approves before anything touches the database
- [Small commits](small-commits.md) — one commit per change, with the why in the message
- [Test before saying «done»](test-first.md) — `dotnet test` plus a hand check; if it could not be tried, say so plainly

## Client and business
- [Fernhill Nursery](client-fernhill.md) — Dana, the owner: watering, stock and weekend sales; talks by text message
- [Peak season](peak-season.md) — March to June; no big changes on a Friday

## The system
- [Irrigation scheduler](irrigation-scheduler.md) — four zones, when it waters and for how long; the decision lives in `Scheduler.cs`
- [Moisture sensors](irrigation-sensors.md) — calibration, odd readings and what to do when one dies
- [Plant stock](stock-plants.md) — the `stock_plants` table, movements and low-stock alerts
- [Sales with Stripe](sales-stripe.md) — checkout, webhook and payment states
- [Repeated payment notices](repeated-payment-notices.md) — the same payment notice arrives several times
- [Text alerts](sms-alerts.md) — low stock and failed watering, with a daily cap so Dana is not bothered
- [Database](database.md) — SQLite, migrations and the nightly backup
- [The Raspberry Pi in the shed](pi-in-the-shed.md) — where it is, how to log in and where to read the watering logs

## Fixes
- [Fix: double watering](fix-double-watering.md) — the greenhouse zone watered twice after a power cut
- [Fix: negative stock](fix-negative-stock.md) — two sales at the same moment left the stock at minus one
- [Fix: duplicate webhook](fix-duplicate-webhook.md) — payments counted twice because of repeated notices
- [Fix: daylight saving](fix-daylight-saving.md) — DST

## Pending
- [Pending](pending.md) — what is left, in order; read before proposing anything new
