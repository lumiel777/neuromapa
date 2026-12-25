# Handoff: fixed-schedule watering (v1)

Notes from the April 2025 handoff, when the watering was still on a fixed schedule. It is no longer used: the watering
has decided by moisture since August 2025.

- The schedule was in `config/watering-times.json`: two slots a day in summer, one in winter.
- The pump was switched on with a relay on pin 17 of the Pi.
- The details for each season were in `docs/irrigation-v1.md`.
- Known problem back then: it watered even when it rained. The sensors solved it.
