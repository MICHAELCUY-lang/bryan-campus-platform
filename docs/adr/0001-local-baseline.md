# 0001 Establish a local Docker Compose baseline

## Decision

Use the template's Docker Compose setup with PostgreSQL as the first verified development environment.

## Alternatives considered

- Start directly with a cloud deployment before verifying the application.
- Use a local SQLite-only run.

## Why

Compose verifies the application, database connectivity, persistent volume, health checks and API behavior together. PostgreSQL also matches the self-hosted database requirement.
