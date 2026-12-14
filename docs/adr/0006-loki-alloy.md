# 0006 Collect pod logs with Loki and Alloy

## Decision

Use single-binary Loki with a persistent volume and a seven-day retention policy, plus Alloy as a DaemonSet that reads Kubernetes pod logs. Grafana queries Loki by `request_id`.

## Alternatives considered

- CloudWatch Logs with Fluent Bit, which does not match the `loki-alloy` personal variant.
- Promtail, which is not the variant's requested collector.

## Why

The stack matches the assigned variant and runs within the two-node lab cluster. Cache components are disabled to fit the lab VMs. Seven-day log retention limits disk use; the database backup lifecycle remains 30 days separately.
