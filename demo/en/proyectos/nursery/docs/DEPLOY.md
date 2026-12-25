# Deploy

## The API (VPS)

1. `dotnet publish src/Nursery.Api -c Release -o publish`
2. Copy `publish/` to the VPS, into a new folder with the date.
3. Point the `current` link at that folder and restart the `nursery-api` service.

The credentials go in the service's environment file, on the VPS. The database is backed up every night; before a
migration, a manual backup.

## Irrigation (Raspberry Pi)

The Pi runs the `irrigation` service. To install it from scratch:

1. Write the system to the card and turn on the nursery's VPN.
2. Copy the published `src/Nursery.Irrigation` for ARM and create the service with automatic restart.
3. Connect the sensors as in [SENSOR-GUIDE.md](SENSOR-GUIDE.md) and calibrate them.
4. Try it first with the outdoor bed zone.

If the internet drops, the Pi keeps watering with what it last knew and uploads the readings when it is back.
