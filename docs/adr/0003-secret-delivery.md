# 0003 Deliver runtime secrets from a cloud secret manager

## Decision

Production secrets will be stored in the selected cloud secret manager and delivered to the workload as files or environment variables.

## Alternatives considered

- Commit development secrets to the repository.
- Store long-lived cloud keys in the image.

## Why

The rubric requires that secrets stay outside Git, images, Terraform state and CI logs. The template already supports `*_FILE` secret inputs.
