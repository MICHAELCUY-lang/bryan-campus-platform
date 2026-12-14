# 0004 Back up to object storage

## Decision

The MySQL CronJob runs at `31 5 * * *` UTC. An init container writes a consistent mysqldump to a shared temporary volume; an AWS CLI container uploads it to the `mysql/` prefix in S3 using the node instance role. S3 expires that prefix after 30 days. Attachments use a separate prefix and are excluded from the backup expiration rule.

## Alternatives considered

- Keep backups only on the database VM.
- Use a manual export without a restore test.

## Why

S3 survives loss of a k3s node and has an explicit 30-day lifecycle. A manual Job uploaded a dump; an episode was deleted and restored from the latest object. The shared local-path MySQL PVC remains a single-node failure risk, so the restore procedure is the recovery mechanism.
