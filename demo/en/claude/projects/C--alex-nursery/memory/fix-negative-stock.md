---
name: fix-negative-stock
description: Fix: two sales of the last plant at the same moment left the stock at minus one
metadata:
  node_type: memory
  type: project
---

**What happened.** One Saturday the last jasmine was sold twice: once at the counter and once on the website, a few
seconds apart. The stock ended at minus one.

**Why.** The code read the stock, checked that there was enough and then deducted, in two separate steps. The other
sale slipped in between.

**The fix.** A single `UPDATE` that deducts only if there is enough, inside a transaction (see [[stock-plants]]). If
there is not enough, the sale is refused and the web customer sees "out of stock". Fixed in commit `4e7a1c9`.

Tested with two simultaneous sales from two terminals: one goes through and the other gets "out of stock".
