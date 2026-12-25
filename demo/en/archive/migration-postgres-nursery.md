# Migrating the nursery to PostgreSQL (dropped)

In September 2025, after trailbot moved to PostgreSQL, doing the same for the nursery was evaluated.

It was dropped:
- The nursery has a single till and one write at a time is enough.
- With SQLite, backing up and restoring is copying a file; Dana does not pay for one more service.
- The concurrency problems there were (the negative stock) were solved with a short transaction, not with another
  database.

Think about it again if it opens a second location with its own till.
