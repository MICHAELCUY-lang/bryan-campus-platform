# 0003 Deliver runtime secrets from a cloud secret manager

## Decision

AWS SSM SecureString holds the generated database passwords and application secret. `ops/setup_secrets.py` syncs values into the Kubernetes Secret through Systems Manager; the app reads environment variables. The server and agent use LabInstanceProfile, while ECR image pulls use a short-lived registry token stored as an imagePullSecret.

## Alternatives considered

- Commit development secrets to the repository.
- Store long-lived cloud keys in the image.

## Why

Learner Lab provides LabInstanceProfile and does not allow creation of arbitrary IAM roles. Terraform stores only a harmless placeholder for the application secret and ignores its value after rotation. The actual values never appear in the repository or report. The Kubernetes Secret needs an explicit sync and pod restart after rotation.
