# CSS4003 DevOps 2 Final Project Report

Draft updated 29 November 2026. This report records the verified local development milestone. Cloud deployment and the remaining assessment demonstrations are pending.

Student Michael Bryan Mandey

Student ID S26078853

Repository https://github.com/MICHAELCUY-lang/bryan-campus-platform

Current baseline commit e98597b. Final tag pending until the cloud implementation and evidence are complete.

Cloud track pending selection and account access.

Demo video pending recording. Local application URL http://localhost:8000. Public deployment URL pending.

## 0 My variant

The student reported that the instructor permitted proceeding to the next step. Personal variant parameters remain unassigned in this draft. Local defaults are recorded below as implementation facts.

- theme and resource_prefix pending confirmation
- vpc_cidr pending cloud configuration
- db_engine PostgreSQL 17.6 used for local development
- clickhouse_required pending confirmation and analytics currently disabled
- cluster and logging_stack pending cloud implementation
- password_min_length local default 12
- password_require_symbol pending confirmation against the final policy
- hpa_cpu_target, alert_error_rate_pct and alert_p95_ms pending
- backup_cron_utc and backup_retention_days pending

## 1 Architecture

The local service runs as a FastAPI container built from the instructor's template. Requests enter through host port 8000 and reach the application container. The application connects to PostgreSQL on the Compose network and stores attachments in a Docker volume. PostgreSQL has a persistent named volume and its port is internal to Compose. The production diagram will be added after the cloud topology is implemented.

Local request path Browser or API client -> host port 8000 -> FastAPI -> PostgreSQL and uploads volume.

Evidence compose.yaml, Dockerfile and docs/evidence/local-runtime.txt.

## 2 Linux operations

The local Docker image includes an HTTP health check. Operational backup, restore and healthcheck scripts, scheduled jobs and automated VM bootstrap are pending implementation. Linux operations evidence will include successful runs and failure exit codes.

## 3 Git workflow

Template source https://github.com/weeebdev-edu/css4003-final-project at commit 8d2f9d69b56be7757c4ef9e8d60e8b980e6f7dea.

The local project contains the template and student identity configuration. Public repository creation is awaiting approval to publish the identifying data in its description. Branch protection, merged PRs, Releases, CHANGELOG and a full-history gitleaks result are pending. The repository URL and final commit will be recorded after verification.

## 4 Cloud and network

Cloud account, VPC, subnet CIDR, firewall rules and VM identities are pending. The local PostgreSQL container exposes port 5432 within the Compose network. A failed external connection to the production database and evidence of workload identity are still required.

## 5 Docker and registry

The multi-stage Dockerfile installs dependencies into a virtual environment and copies the application into the runtime image. The runtime process uses uid 10001 and gid 10001. The measured local image size is 449875280 bytes, approximately 429.0 MiB. The local tag is campus-app:dev. Publishing SHA and semver tags to the cloud registry is pending.

Both local containers reported healthy. GET /healthz returned status ok. GET /readyz reported ready true with database and storage checks true.

Evidence Dockerfile, compose.yaml and docs/evidence/local-runtime.txt.

## 6 Orchestration

Kubernetes deployment is pending. Required evidence includes nodes, at least two app replicas, probes, resource requests and limits, Service, Ingress, HPA scaling, ConfigMaps, Secrets, database persistence, rolling update and rollback. A node failure drill will be recorded if required for the selected cluster.

## 7 Database roles policy and backups

PostgreSQL 17.6 runs in the local postgres container. Its data is persisted in the bryan-devops-final_pgdata Docker volume. Local API create, read and update operations succeeded. The application password checker rejected a weak input and accepted a strong input during the initial smoke test. The existing automated suite also covers CRUD, attachment transfer and password checks.

Separate production admin, app_rw and app_ro privileges, database password enforcement, scheduled object-storage backups, retention and a destructive restore demonstration are pending. The Compose initialization role requires further hardening for production. ClickHouse remains subject to the instructor's configuration requirements.

Evidence compose.yaml, app/sql, tests/test_app.py and docs/evidence/local-tests.txt.

## 8 Secret management

Local secrets were generated randomly into .env. Git ignore rules exclude .env and the working download directory. Cloud secret storage, delivery into pods, rotation evidence, image history review and a full-history secret scan are pending.

Evidence .gitignore and app/config.py. Secret values are omitted from this report and evidence files.

## 9 Security checks

The local ruff lint check passed and all nine Python files checked by the formatter were already formatted. The application test suite passed eight tests. One upstream TestClient deprecation warning was reported.

Blocking CI gates for gitleaks, Trivy HIGH and CRITICAL findings, dependency audit, IaC scanning and password policy are pending. A PR blocked by a gate and the corrective commit will be linked here. Accepted security exceptions have not been assessed.

Evidence docs/evidence/local-tests.txt, docs/evidence/local-lint.txt and docs/evidence/local-format.txt.

## 10 Monitoring

The local /metrics endpoint returned HTTP 200 during the smoke test. Prometheus and Grafana example configurations are present under deploy/local. Running and verifying the monitoring stack, app/node/database targets, an exported dashboard and three alert rules including an intentionally triggered alert are pending.

## 11 Logging

The application is configured for JSON logs on stdout and its request middleware assigns a request_id. Central collection, query evidence tracing one request and configured log retention are pending.

Evidence app/logs.py and app/main.py. Configuration inspection is the current evidence for this section.

## 12 CI and CD

The template workflow .github/workflows/ci.yml contains lint, formatter and pytest checks. These checks passed locally. Verified GitHub runs, build and publish stages, deployment on main, approved release deployment, cloud authentication and a rollback workflow are pending.

## 13 Infrastructure as code

Terraform implementation, documented variables and outputs, state storage, a clean post-apply plan and destroy followed by apply evidence are pending cloud selection and implementation.

## 14 Decisions

Four ADRs remain to be written after the production decisions are made. Topics to resolve include cluster topology, logging, secret delivery and backup strategy. PostgreSQL is currently the default provided by the local template.

## 15 Cost and teardown

Cloud cost estimation and a pricing calculator link are pending selection of the cloud architecture. Cloud teardown evidence is pending. Local application and database containers remain running for development.

## 16 Reflection

The completed milestone establishes a working local baseline with database connectivity, persistent volumes, a non-root container and passing application checks. The next milestone is to publish the repository, establish its PR workflow and implement cloud infrastructure. The student's final reflection will be completed after the deployment and recovery demonstrations.

## Source documents

Assignment final-project devops.pdf. Rubric final-project-rubric devops.pdf. Structure follows final-project-report-template.pdf from the instructor's shared Drive folder.

https://drive.google.com/drive/folders/1l-OtNJOlF2n2F6_b2VWnPHBq6JCzjGD0
