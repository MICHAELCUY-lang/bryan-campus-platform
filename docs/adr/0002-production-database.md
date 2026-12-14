# 0002 Keep the production database self hosted

## Decision

The assigned MySQL engine runs in a single-replica StatefulSet on k3s with a 10 GiB PVC. Admin creates the schema separately; the app uses app_rw with DML grants only, and app_ro has SELECT only.

## Alternatives considered

- Use a managed cloud database.
- Use SQLite in the application container.

## Why

The variant requires MySQL and the assignment forbids managed databases. The StatefulSet permits a persistent volume and automated backups, but the local-path PVC is tied to its node. This is a limitation during an agent-node outage; restoring from S3 is the recovery path.
