---
name: small-commits
description: One commit per change, with a message that says what was wrong and why the change fixes it
metadata:
  node_type: memory
  type: feedback
---

One commit per change. The message says what was wrong and why the change fixes it; the how is already in the diff.

**Why:** Alex reads the history when Dana mentions something odd ("it did not water on Tuesday") and needs to find
quickly what changed that day.

**How to apply:** if a request mixes two things (say, a watering fix and a dashboard label), they go in two commits.
No "assorted fixes". trailbot has its own version of this rule: [[small-prs]].
