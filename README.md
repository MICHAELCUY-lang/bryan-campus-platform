# Podcast episodes DevOps platform

CSS4003 DevOps 2 final project for Michael Bryan Mandey (S26078853). The source is the instructor's [FastAPI template](https://github.com/weeebdev-edu/css4003-final-project). The personal variant uses AWS Learner Lab, MySQL, two-node k3s and Loki/Alloy. See [REPORT.md](REPORT.md) for the complete variant table and evidence status.

The repository currently contains implementation files and a verified Python test suite. The AWS deployment, cloud backups and monitoring demonstrations require an active Learner Lab session and are not yet evidenced.

```mermaid
flowchart LR
  U[User] --> I[Traefik ingress on public k3s server]
  I --> A[FastAPI replicas on server and agent]
  A --> D[(MySQL StatefulSet and PVC)]
  A --> S[S3 attachments]
  C[GitHub Actions] --> E[ECR image registry]
  E --> A
  M[Secrets Manager or SSM] --> A
  A --> P[Prometheus and Grafana]
  A --> L[Loki and Alloy]
  B[MySQL backup CronJob] --> O[S3 backup bucket, 30 day lifecycle]
```

Terraform creates a VPC at `10.137.0.0/16`, a public server subnet, private agent subnet, NAT, ECR, backup bucket and two EC2 instances. Both instances use the Learner Lab instance profile. The private agent has no public IP. The MySQL Service is internal to Kubernetes; no database port is exposed to the internet. The S3 bucket stores attachments separately from dumps, and its 30-day lifecycle applies only to `mysql/` backup objects. The NAT gateway incurs hourly charges while running. For cost planning, consult [EC2 T3 prices](https://aws.amazon.com/ec2/instance-types/t3/) and [VPC NAT pricing](https://aws.amazon.com/vpc/pricing/); the two t3.medium instances plus NAT are roughly US$0.13 per hour before storage, public IPv4 and data processing.

## Local development

Copy `.env.example` to `.env`, replace every example secret locally and run `docker compose up --build`. MySQL is the default Compose database. `GET /readyz`, `GET /info`, `GET /metrics` and `/docs` provide basic checks. `docker compose --profile monitoring up --build` adds local Prometheus and Grafana. Never commit `.env`.

Run `python -m pytest -q`, `python -m ruff check .` and `python ops/password_policy_check.py` for local checks. The password variant accepts a password of at least 13 characters without a symbol, but still requires upper and lowercase letters and a digit in the application checker.

## AWS Learner Lab deployment

1. Start the Learner Lab session and refresh its short-lived AWS CLI credentials in your local AWS profile. Run `aws sts get-caller-identity` before applying.
2. In `terraform/`, run `terraform init`, `terraform plan -out=plan.bin` and review the cost and resources. Then run `terraform apply plan.bin`. Keep state and plan files out of git. Terraform outputs provide the server public IP and registry URL.
3. Check `/var/log/cloud-init-output.log` and `sudo kubectl get nodes -o wide` on the server. The agent joins by reading a short-lived k3s token from SSM SecureString through `LabInstanceProfile`.
4. Build and push a SHA-tagged image to ECR. Create required SSM secret values outside Terraform, provision the MySQL database and roles as admin, then sync secrets into a Kubernetes Secret. Set the ECR image in `k8s/deployment.yaml` and apply manifests in namespace order.
5. Install metrics-server, Prometheus, Grafana, Loki and Alloy. Verify app, node and MySQL targets, test all three alert rules and capture a `request_id` query in Loki.
6. Set the GitHub `prod` Environment approval and deployment runner, then confirm PR, main and tag workflows. Record command output, links and screenshots in `REPORT.md` before exporting the PDF.

Steps 4 to 6 are deployment tasks, not claims of a completed run. The example Secret manifest is a schema only; do not apply it with placeholder values. The app must start with `DB_CREATE_SCHEMA=false` after the admin migration, so `app_rw` needs DML only.

## Operations

When the app is down: run `kubectl get pods,svc,ingress,hpa,pvc -n dv-mandey-michaelbrya-1364`, `kubectl describe pod`, `kubectl logs`, `curl -i /readyz`, `sudo journalctl -u k3s`, and check security groups and the MySQL PVC. For rollback, use `kubectl rollout undo deployment/dv-mandey-michaelbrya-1364-app -n dv-mandey-michaelbrya-1364`, then verify `/info` and `/readyz`.

MySQL backup scripts are in `ops/`. The CronJob runs at `31 5 * * *` UTC and uploads to S3 via the instance role. Before restoring, record the latest object key, download the dump to a controlled environment, run `ops/restore.sh`, and verify the expected row count. Capture a before/after record for the report.

Demo video: pending user recording after the platform is live. Final report PDF: [draft](outputs/DevOps-final-report-draft.pdf).
