---
name: pi-in-the-shed
description: The Raspberry Pi that runs the watering: where it is, how to log in over the VPN and where to read the logs
metadata:
  node_type: memory
  type: reference
---

The Pi is in the shed, in the waterproof box next to the pump panel. It runs the irrigation scheduler
([[irrigation-scheduler]]) and sends the sensor readings to the API every five minutes.

- Log in over the nursery's VPN; the user and the password are Alex's, they do not go in notes.
- The service is called `irrigation` and its logs are read with journalctl.
- If the internet drops, it keeps watering with what it last knew and uploads the readings when it is back.

How to install it from scratch: `docs/DEPLOY.md`.
