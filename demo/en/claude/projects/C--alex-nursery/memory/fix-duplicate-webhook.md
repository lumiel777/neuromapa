---
name: fix-duplicate-webhook
description: Web purchases recorded twice because Stripe resends notices it already delivered; now each payment counts once
metadata:
  node_type: memory
  type: project
---

**Symptom.** Some web purchases showed up twice in the till and took too much from the stock.

**Cause.** Stripe retries the webhook when the answer is slow and sometimes resends a payment notice it had already
delivered. The code treated every notice as a new payment.

**Solution.** The payment id is saved with a unique constraint before touching the stock; if it was already there, the
webhook answers 200 and does nothing else. It also answers right away and leaves the heavy work for later, so Stripe
does not retry.

Checked by resending one notice ten times from the Stripe test dashboard: only one purchase was left.
