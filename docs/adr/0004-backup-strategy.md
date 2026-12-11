# 0004 Back up to object storage

## Decision

Database backups will be scheduled to object storage with a lifecycle retention rule defined by the personal variant.

## Alternatives considered

- Keep backups only on the database VM.
- Use a manual export without a restore test.

## Why

Object storage supports durable retention and the rubric requires both a scheduled backup and a demonstrated restore.
