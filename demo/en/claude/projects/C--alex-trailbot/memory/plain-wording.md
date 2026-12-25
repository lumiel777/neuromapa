---
name: plain-wording
description: What the bot says is short, friendly and free of jargon; users read it on a trailhead with one bar of signal
metadata:
  node_type: memory
  type: feedback
---

Every message the bot sends is short, friendly and free of jargon: no stack traces, no "internal error 500". If something
fails, say what the user can do next ("try again in a minute").

**Why:** users read the answers on a trailhead with one bar of signal. A long or confusing message is worse than none.

**How to apply:** keep answers under six lines, put the trail name first, and write numbers the way a hiker says them
("11 km", not "11.0 kilometres"). The list of commands is in `docs/COMMANDS.md`.
