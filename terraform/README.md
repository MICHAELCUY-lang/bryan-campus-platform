# AWS Learner Lab Terraform

This configuration provisions the personal variant in us-east-1: a
`10.137.0.0/16` VPC, public server and private agent subnets, NAT, security
group, two t3.medium k3s instances, ECR, S3 with a 30-day MySQL backup
lifecycle, and an SSM SecureString placeholder. The default resource prefix
is `dv-mandey-michaelbrya-1364`. Local state and `terraform.tfvars` are
excluded from Git.

Start Learner Lab and install its temporary AWS CLI credentials outside
this repository. Verify the account with `aws sts get-caller-identity`.
Then run `terraform init`, `terraform validate`, `terraform plan -out=plan.bin`
and `terraform apply plan.bin` from this directory.

Learner Lab currently denies `s3:GetBucketObjectLockConfiguration`. If an
initial apply creates the bucket but exits on that read, verify the bucket
with `aws s3api head-bucket`, untaint only its confirmed state with
`terraform untaint aws_s3_bucket.backups`, then run
`terraform apply -refresh=false`. A subsequent
`terraform plan -refresh=false` should report no changes. Do not use
`-refresh=false` to conceal drift; confirm the relevant resources through
AWS APIs first.

The 16 December lifecycle proof used the same files and variant CIDR in
separate local state with the temporary `-cycle` prefix. It applied 24
resources, reached a clean plan and two Ready k3s nodes, then destroyed all
24 resources. See `docs/evidence/terraform-lifecycle.txt`. Production stays
running for the student's video; destroy it after recording and preserving
the required evidence.
