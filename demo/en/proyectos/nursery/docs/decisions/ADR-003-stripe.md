# ADR-003: charge with Stripe

**Status:** accepted (June 2025).

## Context

The nursery's customers are local and pay by card. Dana already uses Stripe at the counter.

## Decision

The website charges with Stripe's checkout and receives the result by webhook.

## Consequences

- The webhook has to be idempotent: the same notice can arrive several times. Each payment is processed only once, by
  its id (the `payments` table in [DATA-MODEL.md](../DATA-MODEL.md)).
- The webhook answers in under five seconds; the heavy work comes later.
- Website and counter sales end up in the same place for Dana.
