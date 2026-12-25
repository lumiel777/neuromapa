---
name: sms-alerts
description: Text alerts to Dana: low stock and failed watering, with a daily cap and quiet hours so she is not bothered
metadata:
  node_type: memory
  type: project
---

The system texts Dana in two cases:

- **Low stock:** a species went below its minimum ([[stock-plants]]).
- **Failed watering:** a zone did not water when it should have, or a sensor died ([[irrigation-sensors]]).

Rules so it does not become a nuisance:
- at most 5 alerts a day; the extra ones are gathered into a summary at 7 pm;
- nothing between 10 pm and 7 am, except a failed greenhouse watering in summer;
- one alert per species per day, even if the stock keeps dropping.

Sending goes through a messaging service with an approved template. The template is in the service's dashboard, not in
the repo.
