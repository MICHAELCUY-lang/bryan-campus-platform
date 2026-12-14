# 0005 Use two-node k3s in AWS Learner Lab

## Decision

Provision one k3s server in the public subnet and one agent in the private subnet with Terraform and cloud-init. The VMs use `LabInstanceProfile`; Systems Manager is the administration channel, with no public SSH rule.

## Alternatives considered

- EKS, which requires more permissions and costs than the lab budget supports.
- A single VM, which would not satisfy the `k3s-2-nodes` personal variant.

## Why

Two nodes demonstrate rescheduling of the stateless app during an agent failure. The server exposes Traefik on 80/443. MySQL's local-path PVC remains bound to the agent, so a full database failover is not claimed; S3 backup and restore cover recovery.
