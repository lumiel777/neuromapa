---
name: fix-double-watering
description: Fix: after a power cut, the greenhouse zone watered twice on the same day
metadata:
  node_type: memory
  type: project
---

**What happened.** After a power cut the Pi started without knowing that it had already watered that morning, and the
greenhouse zone watered again. Twice in one hot day is fine; twice on a cloudy day rots the seedlings.

**Why.** The watering log lived in memory and was lost with the power.

**The fix.** Every watering is written to disk when it finishes, and the scheduler asks `AlreadyWateredToday` before
deciding (see [[irrigation-scheduler]]).

Tested on Sept 12 with a real power cut: the breaker was switched off at 7:30, after the greenhouse slot, and when the
power came back it did not water again.
