# 0002 Keep the production database self hosted

## Decision

The production database will run as a self-hosted PostgreSQL or MySQL service according to the assigned variant.

## Alternatives considered

- Use a managed cloud database.
- Use SQLite in the application container.

## Why

The assignment requires a self-hosted database, separate database roles, backups and a restore demonstration.
