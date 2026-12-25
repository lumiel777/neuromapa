---
name: repeated-payment-notices
description: Stripe sends the same payment notice several times: each payment is processed only once, by payment id
metadata:
  node_type: memory
  type: project
---

Stripe retries the webhook when the answer is slow or fails, and sometimes sends the same payment notice two or three
times even when it went through. If every notice is processed, the same approved payment takes the stock twice and the
sale shows up twice in the till.

The rule: each payment is processed **only once, by its id**. The payment id is saved before touching the stock, with a
unique constraint on the payments table; if the id was already there, the notice is answered with 200 and nothing else
is done.

Always answer fast (under five seconds) and leave the heavy work for later: if Stripe does not get the 200 in time, it
sends the notice again. The whole payment flow is in [[sales-stripe]].
