---
name: fix-daylight-saving
description: Fix: the clock change moved the watering slots by one hour; now everything is computed in local time
metadata:
  node_type: memory
  type: project
---

**What happened.** On the day the clocks changed, the watering slots moved by an hour and the greenhouse was watered
in full sun.

**Why.** The scheduler mixed the Pi's clock (UTC) with the nursery's local time.

**The fix.** All slot arithmetic now uses the nursery's local time zone (America/Los_Angeles) and converts to UTC only
when it talks to the log. If the Pi's own time zone is ever wrong, fix the system setting, not the code. See
[[irrigation-scheduler]]. The same family of bug bit trailbot's forecasts: [[fix-timezone]].
