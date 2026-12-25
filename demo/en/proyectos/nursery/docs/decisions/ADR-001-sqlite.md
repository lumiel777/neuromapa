# ADR-001: SQLite instead of a database server

**Status:** accepted (March 2025).

## Context

The nursery has about three hundred species, about forty sales a day in season and one sensor reading every five
minutes per zone. Alex maintains the system alone and charges a small monthly fee.

## Decision

Use SQLite: one file on the API's VPS.

## Consequences

- Backing up is copying a file, and so is restoring.
- Only one write at a time: enough for this volume, but sales have to deduct stock in a short transaction (see
  [DATA-MODEL.md](../DATA-MODEL.md)).
- If the nursery opens another location with another till, review this decision.
