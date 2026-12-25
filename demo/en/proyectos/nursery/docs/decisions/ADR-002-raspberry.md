# ADR-002: a Raspberry Pi at the nursery decides the watering

**Status:** accepted (April 2025).

## Context

At the nursery the internet drops several times a month, sometimes for hours. Watering that depends on the VPS does
not water when it is needed most: on stormy windy days, which cut both the power and the cable.

## Decision

The irrigation scheduler runs on a Pi in the shed, with the sensors connected directly. The VPS only receives the
readings and shows the state on the dashboard.

## Consequences

- Watering keeps working without internet. The algorithm is in [IRRIGATION.md](../IRRIGATION.md).
- Updating the scheduler means logging in over the VPN.
- The Pi needs to keep on disk what it has already watered, in case the power goes.
