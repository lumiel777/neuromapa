---
name: database
description: Database
metadata:
  node_type: memory
  type: reference
---

The database is **SQLite**, a single file on the API's VPS. It is plenty for the nursery's volume and it is backed up
by copying a file (why SQLite and not something else: ADR-001-sqlite.md, in the project's decisions).

- Migrations with the API's migration command; never by hand in production.
- Backup every night at 3 am, with seven days of history, plus a weekly copy outside the VPS.
- Before migrating in production: manual backup and tell Alex.

Every table, with its columns, is in DATA-MODEL.md.
