# CSS4003 DevOps 2 Final Project Report

Draft updated 13 December 2026. This report records the verified local baseline, GitHub Releases, AWS network and two-node k3s cluster. The application and remaining assessment demonstrations are still being deployed.

Student Michael Bryan Mandey

Student ID S26078853

Repository https://github.com/MICHAELCUY-lang/bryan-campus-platform

Current baseline commit 67c038e. GitHub releases v0.1.0, v0.2.0 and v1.0.0 are published.

Cloud track: AWS Learner Lab, account 470415945184, region us-east-1. Network and two-node k3s cluster applied on 13 December 2026. Application deployment remains pending.

Demo video pending recording. Local application URL http://localhost:8000. Public deployment URL pending.

## 0 My variant

The instructor's personal variant image supplied by the student specifies the following values. Configuration in git is identified separately from live cloud evidence.

| Field | My value | Applied in / verification status |
|---|---|---|
| theme | Podcast episodes | `app/db.py`, `/api/episodes`, `.env.example`, `k8s/configmap.yaml` |
| resource_prefix | `dv-mandey-michaelbrya-1364` | `terraform/variables.tf`, `k8s/`, cloud resources in `docs/evidence/cloud-nodes.txt` |
| vpc_cidr | `10.137.0.0/16` | `terraform/variables.tf`, applied VPC in `docs/evidence/cloud-nodes.txt` |
| db_engine | `mysql` | `.env.example`, `compose.yaml`, `ops/backup.sh`, `ops/restore.sh`; live MySQL verification pending |
| clickhouse_required | `no` | Analytics disabled unless `CLICKHOUSE_URL` is explicitly supplied |
| cluster | `k3s-2-nodes` | Both nodes Ready; `docs/evidence/cloud-nodes.txt` |
| logging_stack | `loki-alloy` | Installation and log query pending |
| password_min_length | `13` | `app/config.py`, `app/sql/mysql_roles.sql`, `ops/password_policy_check.py` |
| password_require_symbol | `no` | `app/security.py`, `.env.example`, `k8s/configmap.yaml`; MySQL policy LOW |
| hpa_cpu_target | `60` | `k8s/hpa.yaml`; scale test pending |
| alert_error_rate_pct | `2` | `deploy/local/prometheus/alerts.yml`; live firing test pending |
| alert_p95_ms | `600` | `deploy/local/prometheus/alerts.yml`; live firing test pending |
| backup_cron_utc | `31 5 * * *` | `k8s/backup-cronjob.yaml`; cloud run pending |
| backup_retention_days | `30` | S3 lifecycle applied; `docs/evidence/cloud-nodes.txt` |

## 1 Architecture

The local service runs as a FastAPI container built from the instructor's template. The variant configuration targets MySQL in Compose; the earlier local runtime evidence was obtained with PostgreSQL and cannot substantiate a MySQL run. MySQL has a persistent named volume and its port is internal to Compose. The production diagram will be added after the cloud topology is implemented.

Planned local request path: Browser or API client -> host port 8000 -> FastAPI -> MySQL and uploads volume.

Evidence compose.yaml, Dockerfile and docs/evidence/local-runtime.txt.

## 2 Linux operations

The local Docker image includes an HTTP health check. MySQL backup and restore scripts and a healthcheck script are present. A backup CronJob has the required schedule. Automated VM bootstrap scripts are in `terraform/cloud-init`; the first run failed because Ubuntu's apt repository did not provide `awscli`, and both nodes were recovered through SSM after the script was corrected. A backup run and restore test remain pending.

## 3 Git workflow

Template source https://github.com/weeebdev-edu/css4003-final-project at commit 8d2f9d69b56be7757c4ef9e8d60e8b980e6f7dea.

The local project contains the template and student identity configuration. Branch protection, the required merged PR history and a full-history gitleaks result are pending. CHANGELOG and the repository URL are present.

## 4 Cloud and network

AWS Learner Lab account 470415945184 contains VPC `vpc-0f3fbc378ca577dc0` with CIDR `10.137.0.0/16`, public and private subnets, and server/agent EC2 instances with `LabInstanceProfile`. The private agent has no public IP. Security group permits public 80/443 and internal VPC traffic. Database reachability proof awaits MySQL deployment. See `docs/evidence/cloud-nodes.txt`.

## 5 Docker and registry

The multi-stage Dockerfile installs dependencies into a virtual environment and copies the application into the runtime image. The runtime process uses uid 10001 and gid 10001. The measured local image size is 449875280 bytes, approximately 429.0 MiB. The local tag is campus-app:dev. Publishing SHA and semver tags to the cloud registry is pending.

Both local containers reported healthy. GET /healthz returned status ok. GET /readyz reported ready true with database and storage checks true.

Evidence Dockerfile, compose.yaml and docs/evidence/local-runtime.txt.

## 6 Orchestration

The two-node k3s cluster is running with both nodes Ready (`docs/evidence/cloud-nodes.txt`). Application and MySQL manifests are prepared but not yet applied. Remaining evidence includes two app replicas, HPA scaling, backup, node failure drill, rolling update and rollback.

## 7 Database roles policy and backups

The personal variant requires self-hosted MySQL. Compose, schema SQL, StatefulSet and backup/restore scripts target MySQL. Live MySQL behavior and privileges are not yet verified. Earlier PostgreSQL smoke tests are historical baseline evidence only. Automated SQLite tests cover CRUD, episode fields, attachment transfer and password checks.

The MySQL roles SQL specifies admin, app_rw and app_ro grants and validate_password length 13 with no symbol requirement. Its placeholders must be replaced securely at deployment. S3 lifecycle for `mysql/` was applied and queried: 30-day expiration. Actual privilege tests, backup upload and restore demonstration remain pending. ClickHouse is not required.

Evidence compose.yaml, app/sql, tests/test_app.py and docs/evidence/local-tests.txt.

## 8 Secret management

Local secrets were generated randomly into .env. Git ignore rules exclude .env and the working download directory. Cloud secret storage, delivery into pods, rotation evidence, image history review and a full-history secret scan are pending.

Evidence .gitignore and app/config.py. Secret values are omitted from this report and evidence files.

## 9 Security checks

The local ruff lint check passed and all nine Python files checked by the formatter were already formatted. The application test suite passed eight tests. One upstream TestClient deprecation warning was reported.

Blocking CI gates for gitleaks, Trivy HIGH and CRITICAL findings, dependency audit, IaC scanning and password policy are pending. A PR blocked by a gate and the corrective commit will be linked here. Accepted security exceptions have not been assessed.

Evidence docs/evidence/local-tests.txt, docs/evidence/local-lint.txt and docs/evidence/local-format.txt.

## 10 Monitoring

The local /metrics endpoint returned HTTP 200 during the earlier smoke test. Prometheus and Grafana example configurations are present under deploy/local. Three local alert rules are now configured for error rate above 2%, p95 above 600 ms and database down. Running and verifying the monitoring stack, app/node/database targets and an intentionally triggered alert are pending.

## 11 Logging

The application is configured for JSON logs on stdout and its request middleware assigns a request_id. Central collection, query evidence tracing one request and configured log retention are pending.

Evidence app/logs.py and app/main.py. Configuration inspection is the current evidence for this section.

## 12 CI and CD

The template workflow .github/workflows/ci.yml contains lint, formatter and pytest checks. These checks passed locally. Verified GitHub runs, build and publish stages, deployment on main, approved release deployment, cloud authentication and a rollback workflow are pending.

## 13 Infrastructure as code

Terraform applied the VPC, subnets, routes, NAT, security group, two VMs, ECR, S3 and an SSM placeholder. Learner Lab denies `s3:GetBucketObjectLockConfiguration`, so the first apply halted after creating the bucket; the remaining S3 configuration was applied with `-refresh=false`. State is local and excluded from git. A clean normal refresh plan and destroy/reapply proof are pending.

## 14 Decisions

Four ADR files are present in docs/adr. Their production decisions must be revised and validated against this MySQL, two-node k3s and Loki/Alloy variant before submission.

## 15 Cost and teardown

The live design uses two t3.medium instances and one NAT gateway. Base on-demand compute plus NAT is approximately USD 0.13 per hour before EBS, public IP, data processing and storage. See AWS pricing links in the README. Cloud teardown evidence is pending; resources are currently running and accumulating Learner Lab charges.

## 16 Reflection

The completed milestone establishes a working local baseline with database connectivity, persistent volumes, a non-root container and passing application checks. The next milestone is to publish the repository, establish its PR workflow and implement cloud infrastructure. The student's final reflection will be completed after the deployment and recovery demonstrations.

## Source documents

Assignment final-project devops.pdf. Rubric final-project-rubric devops.pdf. Structure follows final-project-report-template.pdf from the instructor's shared Drive folder.

https://drive.google.com/drive/folders/1l-OtNJOlF2n2F6_b2VWnPHBq6JCzjGD0
