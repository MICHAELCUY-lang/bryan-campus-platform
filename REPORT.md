# CSS4003 DevOps 2 Final Project Report

Updated 16 December 2026. This report records evidence verified in AWS Learner Lab on 13-16 December.

Student Michael Bryan Mandey

Student ID S26078853

Repository https://github.com/MICHAELCUY-lang/bryan-campus-platform

Approved release deployment verified: ECR image `v1.0.1` from main commit `28920f4b923519940a354923fa63f84193cf4349`. Later main merges deployed newer SHA images. GitHub releases v0.1.0, v0.2.0, v1.0.0 and v1.0.1 are published. The protected workflow includes PRs #2 through #9; their review pages and required checks remain available in GitHub.

Cloud track: AWS Learner Lab, account 470415945184, region us-east-1. Network, two-node k3s, MySQL, app, Prometheus, Loki, Alloy and Grafana were applied on 13-14 December 2026.

Demo video pending student recording. Public deployment URL verified on 16 December: http://3.94.82.181. Grafana login: http://3.94.82.181/grafana/. The address can change after a lab restart.

## 0 My variant

The instructor's personal variant image supplied by the student specifies the following values. Configuration in git is identified separately from live cloud evidence.

| Field | My value | Applied in / verification status |
|---|---|---|
| theme | Podcast episodes | `app/db.py`, `/api/episodes`, `.env.example`, `k8s/configmap.yaml` |
| resource_prefix | `dv-mandey-michaelbrya-1364` | `terraform/variables.tf`, `k8s/`, cloud resources in `docs/evidence/cloud-nodes.txt` |
| vpc_cidr | `10.137.0.0/16` | `terraform/variables.tf`, applied VPC in `docs/evidence/cloud-nodes.txt` |
| db_engine | `mysql` | `/info` and `docs/evidence/cloud-app-backup.txt`; MySQL StatefulSet live |
| clickhouse_required | `no` | Analytics disabled unless `CLICKHOUSE_URL` is explicitly supplied |
| cluster | `k3s-2-nodes` | Both nodes Ready; `docs/evidence/cloud-nodes.txt` |
| logging_stack | `loki-alloy` | Both installed; request ID query in `docs/evidence/cloud-observability.txt` |
| password_min_length | `13` | `app/config.py`, `app/sql/mysql_roles.sql`, `ops/password_policy_check.py` |
| password_require_symbol | `no` | `app/security.py`, `.env.example`, `k8s/configmap.yaml`; MySQL policy LOW |
| hpa_cpu_target | `60` | `k8s/hpa.yaml`; live HPA scaled 2 to 5 under load |
| alert_error_rate_pct | `2` | `deploy/k8s/prometheus-values.yaml`; rule healthy; separate lab alert fired |
| alert_p95_ms | `600` | `deploy/k8s/prometheus-values.yaml`; rule healthy; separate lab alert fired |
| backup_cron_utc | `31 5 * * *` | `k8s/backup-cronjob.yaml`; scheduled and manual S3 objects verified |
| backup_retention_days | `30` | S3 lifecycle applied; `docs/evidence/cloud-nodes.txt` |

## 1 Architecture

The deployed architecture is diagrammed in README.md. Traefik on the public server routes to two FastAPI pods on different nodes. The pods use an internal MySQL StatefulSet and S3 for attachments. Both VMs use LabInstanceProfile, and the private agent has no public IP. Prometheus, Loki, Alloy and Grafana run in the cluster.

Request path: user -> public server port 80 -> Traefik -> FastAPI replicas -> internal MySQL and S3.

Evidence compose.yaml, Dockerfile and docs/evidence/local-runtime.txt.

## 2 Linux operations

The local Docker image includes an HTTP health check. MySQL backup and restore scripts and a healthcheck script are present. The CronJob has the required schedule; a manually triggered Job completed, and the scheduled Job later produced `mysql/20261214T055818Z.sql` in S3. A deleted episode was restored from an earlier S3 dump. Automated VM bootstrap scripts are in `terraform/cloud-init`; the first run failed because Ubuntu's apt repository did not provide `awscli`, and both nodes were recovered through SSM after the script was corrected. Evidence: `docs/evidence/cloud-app-backup.txt` and `docs/evidence/cloud-observability.txt`.

## 3 Git workflow

Template source https://github.com/weeebdev-edu/css4003-final-project at commit 8d2f9d69b56be7757c4ef9e8d60e8b980e6f7dea.

Issue #1 and PRs #2 through #9 track the variant, operations, CI reliability, report, Grafana dashboard, release metadata, MySQL password rotation and final submission evidence. All eight were merged after `test` and `gates` passed. Branch protection requires a PR, both checks and resolved conversations on `main`. Gitleaks passed. Four SemVer Releases and CHANGELOG.md exist. The eight PRs were merged across 14-16 December; this is a short span for the rubric's "over time" wording.

## 4 Cloud and network

AWS Learner Lab account 470415945184 contains VPC `vpc-0f3fbc378ca577dc0` with CIDR `10.137.0.0/16`, public and private subnets, and server/agent EC2 instances with `LabInstanceProfile`. The private agent has no public IP. Security group permits public 80/443 and internal VPC traffic. MySQL is an internal Kubernetes Service; a workstation TCP attempt to public port 3306 timed out. See `docs/evidence/cloud-nodes.txt` and `docs/evidence/cloud-observability.txt`.

## 5 Docker and registry

The multi-stage Dockerfile runs as uid 10001 and gid 10001. An earlier local image measured 449875280 bytes, approximately 429.0 MiB. GitHub Actions built and pushed SHA image `28920f4b923519940a354923fa63f84193cf4349`. The approved release promoted the same manifest to ECR tag `v1.0.1`, digest `sha256:49d0f130979dfcf241a14b1a85daad014809861c28941917fdd31c45c6522ade`. Kubernetes ran this tag during release verification, never `latest`.

Both local containers reported healthy. GET /healthz returned status ok. GET /readyz reported ready true with database and storage checks true.

Evidence Dockerfile, compose.yaml and docs/evidence/local-runtime.txt.

## 6 Orchestration

Two k3s nodes were Ready (`docs/evidence/cloud-nodes.txt`). Two application replicas were Ready on separate nodes, MySQL was Ready on the private agent with a Bound 10 GiB PVC, Service and Ingress existed, and the HPA target was 60% (`docs/evidence/cloud-app-backup.txt`). A 100-second, 20-worker drill completed 10,290 requests with zero errors; HPA rose from 2 to 5 replicas at 110%/60% CPU. A rolling update of the app security context succeeded and `/readyz` stayed healthy. A rollback from CI image `d39d58f4` to `9c863cb` succeeded at five replicas and `/readyz` was 200; the CI image was restored and smoke-tested. The public server node was fully cordoned and drained. Its app pod rescheduled to the agent. The first drill had six brief public failures while the single Traefik pod moved. After installing two Traefik replicas on separate nodes, the repeated full drain returned 26 successful `/readyz` probes and zero failures. Both nodes, Traefik and Grafana recovered after uncordon. See `docs/evidence/cloud-node-failure.txt`. The single worker-local MySQL PVC still limits survival of an agent VM failure.

## 7 Database roles policy and backups

The personal variant runs self-hosted MySQL in a StatefulSet with a Bound 10 GiB PVC. The public `/info` reports `db_engine=mysql`; `/readyz` confirms connectivity. Automated SQLite tests cover CRUD, episode fields, attachment transfer and password checks. See `docs/evidence/cloud-app-backup.txt`.

The MySQL initialization script created admin, app_rw, app_ro and backup roles and set validate_password length 13 with LOW policy. `app_ro` SELECT succeeded while INSERT was denied; `app_rw` DROP TABLE on a disposable test table was denied. The backup CronJob uploaded a dump to S3, and an episode was deleted then restored from the latest dump. S3 lifecycle for `mysql/` was applied and queried: 30-day expiration. See `docs/evidence/cloud-app-backup.txt`. ClickHouse is not required.

Evidence compose.yaml, app/sql, tests/test_app.py and docs/evidence/local-tests.txt.

## 8 Secret management

Six application secrets were generated in SSM SecureString and synced to a Kubernetes Secret by `ops/setup_secrets.py`. A short-lived ECR registry token was synced into an imagePullSecret. Instance roles supply AWS permissions to nodes; no static AWS keys were placed in pods. The Grafana admin credential was rotated in SSM, the Kubernetes Secret and Grafana's database; authenticated dashboard search succeeded afterward. On 16 December, the MySQL `app_rw` password was rotated through SSM with MySQL dual-password rollover, Kubernetes Secret sync, application restart, public database readiness check and old-password removal. See `docs/evidence/cloud-secret-rotation.txt`. Image history review remains pending. GitHub gitleaks passed on protected PRs.

Evidence .gitignore and app/config.py. Secret values are omitted from this report and evidence files.

## 9 Security checks

Ruff checks passed and the application test suite passed nine tests locally. One upstream TestClient deprecation warning was reported.

GitHub Actions run on PR #2 passed gitleaks, dependency audit, password policy, lint, tests and Docker build. Trivy initially blocked the PR on image and IaC findings. IMDSv2 was enabled on both live instances and in Terraform; the app now uses a read-only root filesystem and a rolling update passed. `docs/security-exceptions.md` records the remaining lab-specific findings and `.trivyignore` identifies their rule IDs. The corrected Trivy gate passed on PRs #2, #3 and #4.

Evidence docs/evidence/local-tests.txt, docs/evidence/local-lint.txt and docs/evidence/local-format.txt.

## 10 Monitoring

Prometheus chart 31.2.0 was installed in `monitoring`. Its target API showed both application replicas and both nodes `up` on 13 December. The MySQL exporter returned `mysql_up 1` and Prometheus queried the same value. On 14 December the three variant alert rules were applied and the API showed all three healthy and inactive. A temporary lab drill rule fired with value 1, then was removed; the alerts API returned an empty list after restoration. Grafana chart 10.5.15 and the Podcast Episodes Operations dashboard were installed. On 16 December the dashboard was expanded to 10 panels covering RED, pods/restarts, node CPU/memory, MySQL health and Loki request logs. Authenticated API verification returned all 10 panels, and the public `/grafana/login` page returned 200. Evidence: `docs/evidence/cloud-observability.txt`.

## 11 Logging

The application emits JSON request logs with `request_id`. Loki chart 7.7.0 was installed in single-binary mode with a persistent volume and seven-day retention configuration. Alloy DaemonSet pods were Ready on both nodes. A public GET request returned request ID `9cd81c84ebdc4445`, and Loki returned the matching JSON log line. Evidence: `docs/evidence/cloud-observability.txt`.

Evidence app/logs.py, app/main.py and `docs/evidence/cloud-observability.txt`.

## 12 CI and CD

CI runs lint, formatting, nine tests, gitleaks, dependency audit, password policy, Docker build and Trivy. Its first Trivy failure blocked PR #2; IMDSv2, read-only app root and documented lab exceptions resolved it. Protected merges build SHA-tagged ECR images, roll out through SSM and smoke-test public `/readyz`; PR #4 added retries after an initial runner timeout. Approved release run 49229879732 promoted and deployed `v1.0.1` after the production reviewer approved it. PR #7 and #8 deployment runs 49821358739 and 49822492910 passed. After PR #8, `/info` reported running SHA `27bdca53012098cb25a75998315f70f9fe717d54`, and `/readyz` returned database and storage true. Temporary Learner Lab credentials must be renewed each session. Rollback was exercised through `kubectl rollout undo` and SHA image restoration. See `docs/evidence/github-pipeline.txt` for links.

## 13 Infrastructure as code

Terraform applied the VPC, subnets, routes, NAT, security group, two VMs, ECR, S3 and an SSM placeholder. Learner Lab denies `s3:GetBucketObjectLockConfiguration`, so the first apply halted after creating the bucket; the remaining S3 configuration was applied with `-refresh=false`. State is local and excluded from git. `terraform validate` passed and `terraform plan -refresh=false` reported no changes on 14 December. On 16 December the same files were applied in separate local state with a `-cycle` prefix, the exact personal VPC CIDR and two t3.medium VMs. The same S3 read denial was handled after verifying the bucket; a clean plan followed. Both temporary k3s nodes became Ready. A destroy plan listed 24 removals, destroy completed with 24 resources removed, state was empty and AWS APIs confirmed the temporary VPC, bucket, ECR and SSM placeholder absent. See `docs/evidence/terraform-lifecycle.txt`. Production remains live for the video; a normal-refresh plan is blocked by the Learner Lab policy.

## 14 Decisions

Six ADR files in docs/adr document the local baseline, MySQL, secret delivery, backups, two-node k3s and Loki/Alloy.

## 15 Cost and teardown

The live design uses two t3.medium instances and one NAT gateway. Base on-demand compute plus NAT is approximately USD 0.13 per hour before EBS, public IP, data processing and storage. See AWS pricing links in the README. The separate lifecycle stack was torn down completely with Terraform and AWS API verification. The production stack remains running for the student's video and accumulates Learner Lab charges until its later teardown.

## 16 Reflection

The most difficult issue was Learner Lab's explicit denial of an S3 Object Lock read during Terraform refresh. I confirmed the bucket existed, repaired Terraform's tainted state and applied the remaining settings without refresh; the same recovery worked in the temporary lifecycle stack. Ubuntu's unavailable apt `awscli` package required a corrected cloud-init script and SSM recovery. Prometheus installation initially duplicated a Helm release and competed for node exporter ports; I removed the duplicate and upgraded the original release. The first full node drain briefly interrupted public traffic because Traefik had one replica; a second replica on the other node eliminated probe failures in the repeated drill. The sole MySQL PVC remains tied to the worker, so a worker VM failure would interrupt database access. A durable deployment needs replicated storage or database failover.

## Source documents

Assignment final-project devops.pdf. Rubric final-project-rubric devops.pdf. Structure follows final-project-report-template.pdf from the instructor's shared Drive folder.

