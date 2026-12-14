# Security scan exceptions

Reviewed 14 December 2026 against the Trivy report for the AWS Learner Lab deployment. The CI gate blocks other HIGH and CRITICAL findings. `ignore-unfixed: true` excludes upstream OS advisories for which the scanner reports no patched package version; the image is rebuilt during CI and uses current Debian package updates.

| Rule | Reason and boundary | Follow-up outside the lab |
|---|---|---|
| KSV-0014 | The MySQL official image and backup CLI containers need writable runtime paths. The app container has a read-only root filesystem; database data and backup dump use mounted volumes. | Test writable path mounts and enable a read-only root on the other containers. |
| KSV-0118 | MySQL entrypoint and backup images run with their supplied user model so database initialization and dump work. They are internal to the cluster. | Build and verify rootless images with explicit UID/GID. |
| KSV-0109 | `PASSWORD_MIN_LENGTH=13` and `PASSWORD_REQUIRE_SYMBOL=false` in the ConfigMap describe validation policy; they are not passwords. Actual credentials use SSM SecureString and Kubernetes Secret. | Keep policy values in ConfigMap and credentials in Secret. |
| AWS-0104 | Nodes need outbound access for package installation, container pulls, SSM, S3, ECR and AWS APIs in the short-lived lab. No inbound SSH is permitted. | Add VPC endpoints and tighter egress rules. |
| AWS-0131 | Learner Lab EC2 root volumes were created before the encryption finding was discovered. Replacing them would discard the working two-node cluster. S3 backup data is encrypted. | Recreate nodes with encrypted root EBS in a durable account. |
| AWS-0132 | The lab backup bucket uses SSE-S3 AES256 with public access blocked; it lacks a customer-managed KMS key. | Use SSE-KMS with a managed key and tested access policy. |
| AWS-0164 | One public subnet gives the Traefik server a public endpoint for the required live demo. The agent and MySQL remain private. | Front the service with a managed load balancer and remove direct node exposure. |

Both EC2 instances now require IMDSv2 tokens. This finding was fixed in the running account and Terraform and is not suppressed.
