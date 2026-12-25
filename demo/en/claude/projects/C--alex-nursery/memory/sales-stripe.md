---
name: sales-stripe
description: Website sales with Stripe: checkout, webhook, payment states and what happens to the stock in each one
metadata:
  node_type: memory
  type: project
---

The website sells with Stripe's checkout. The flow:

1. The customer fills the cart; when paying, the plant is **reserved** ([[stock-plants]]).
2. Stripe calls `/webhooks/stripe` when the payment state changes.
3. With the payment **approved**, the reservation becomes sold; with **declined** or **expired** (48 hours without
   paying), the plant goes back to for sale.

The credentials go in the API's environment variables, never in the repo or in a note.

Stripe may send the same notice more than once: that is why each payment is processed only once, by its id. What
happened when it was not like that: [[fix-duplicate-webhook]].
