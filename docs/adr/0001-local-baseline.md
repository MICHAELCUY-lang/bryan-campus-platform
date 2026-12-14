# 0001 Establish a local Docker Compose baseline

## Decision

Use the template's Docker Compose setup to verify the application locally, then switch the default database to MySQL for the assigned variant. The earlier PostgreSQL run remains baseline evidence only.

## Alternatives considered

- Start directly with a cloud deployment before verifying the application.
- Use a local SQLite-only run.

## Why

Compose verifies the application, database connectivity, persistent volume, health checks and API behavior together. MySQL matches the personal variant and is used in the cloud StatefulSet.
