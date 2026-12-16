# Demo and defence guide

The student records the 3–5 minute video. Start AWS Learner Lab first. Find the current public IP of EC2 instance `i-067f484df4cbb63c7`; it changes between lab sessions. Keep AWS credentials, SSM decrypted values and Kubernetes Secrets out of the recording.

## Video outline (about four minutes)

1. **0:00–0:35 — Variant and architecture.** Show the variant table at the top of `REPORT.md` and the README diagram. Say: Podcast episodes, MySQL, two-node k3s, Loki/Alloy, VPC `10.137.0.0/16`, backup at `05:31 UTC`, 30-day retention.
2. **0:35–1:15 — Live service.** Open `http://PUBLIC_IP/info`, `http://PUBLIC_IP/readyz` and `http://PUBLIC_IP/api/episodes`. Point out the owner and student ID, MySQL and S3, and both readiness checks. The public IP can be checked in the AWS EC2 console.
3. **1:15–2:10 — Pipeline and release.** Show [PR #2](https://github.com/MICHAELCUY-lang/bryan-campus-platform/pull/2) with the required `test` and `gates` checks, [successful main deployment](https://github.com/MICHAELCUY-lang/bryan-campus-platform/actions/runs/49229671533), and the [approved v1.0.1 release run](https://github.com/MICHAELCUY-lang/bryan-campus-platform/actions/runs/49229879732). Explain SHA images, ECR and the production Environment approval.
4. **2:10–3:10 — Monitoring and logs.** Open `http://PUBLIC_IP/grafana/` and sign in as `admin`. Obtain the current password privately from SSM Parameter Store path `/dv-mandey-michaelbrya-1364/grafana-admin`; do not show it on camera. Open **Podcast Episodes Operations**. Show request rate, error rate, p95 latency, pods, node CPU/memory and MySQL health. In Grafana Explore, use Loki query `{namespace="dv-mandey-michaelbrya-1364"} |= "REQUEST_ID"`, replacing `REQUEST_ID` with a new `X-Request-ID` from a live app response.
5. **3:10–4:00 — Operations evidence.** Show `docs/evidence/cloud-app-backup.txt` (S3 backup and restore), `docs/evidence/cloud-observability.txt` (HPA 2→5, fired alert and rollback), `docs/evidence/cloud-node-failure.txt` (full server drain with zero failed probes), and `docs/evidence/terraform-lifecycle.txt` (isolated apply/destroy). State the remaining limits: the database has a single worker PVC, the eight PRs were merged within a short period, and production teardown follows the video.

For the live presentation, the rubric gives about seven minutes. Expand the architecture, show one real API request and its Loki log, and demonstrate the dashboard. Keep the video available as a fallback when the Learner Lab session expires.

## Questions to practise

- **Why k3s?** The personal variant requires two nodes. k3s fits the Learner Lab credits and runs on the two Terraform EC2 VMs. The server is public for ingress; the agent and database are private.
- **How is the database protected?** MySQL is a Kubernetes internal Service. The EC2 security group exposes only HTTP/HTTPS publicly; a workstation attempt to connect to port 3306 timed out. The app uses `app_rw`, while `app_ro` cannot INSERT and `app_rw` cannot DROP TABLE.
- **How are secrets handled?** Passwords are in SSM SecureString and synced to Kubernetes Secrets. EC2 instance profiles supply AWS permissions. The Grafana admin password was rotated in SSM, Kubernetes and Grafana. The MySQL app password was rotated using dual-password rollover, so the old password worked during rollout and was discarded after readiness passed.
- **How do backup and restore work?** A CronJob runs at `31 5 * * *` UTC and uploads a MySQL dump to S3. The `mysql/` prefix expires after 30 days. A deleted episode was restored from a dump and read back through HTTP.
- **What does the HPA do?** It targets 60% CPU. In a bounded test, 10,290 requests produced no errors and the app grew from two to five replicas. The 2% 5xx and 600 ms p95 alert rules are loaded; a temporary alert was fired to prove evaluation.
- **What remains fragile?** MySQL uses one worker-local PVC. A full server drain succeeded with zero failed public probes after deploying two Traefik replicas. Complete worker loss would still interrupt MySQL. A durable system needs replicated storage or database failover.
- **What happened with Terraform?** Learner Lab explicitly denied an S3 Object Lock read. The bucket was checked directly, state repaired and the remaining settings applied with `-refresh=false`. A separate copy of the same stack reached a clean plan, two Ready k3s nodes and a complete 24-resource destroy. Production remains available for the recording.

Before submission, add the finished video link to `README.md`, refresh the public URL in the report if it changed, export the PDF again, and create a `final` Git tag on the commit you submit.
