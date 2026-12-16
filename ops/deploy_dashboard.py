"""Deploy the Grafana dashboard ConfigMap through S3 and SSM."""

import time
from pathlib import Path

import boto3

PREFIX = "dv-mandey-michaelbrya-1364"
SERVER = "i-067f484df4cbb63c7"
BUCKET = f"{PREFIX}-backups"
KEY = "deploy/grafana/podcast-dashboard.json"
INGRESS_KEY = "deploy/grafana/grafana-ingress.yaml"
ROOT = Path(__file__).resolve().parents[1]


def main() -> None:
    data = (ROOT / "deploy" / "k8s" / "podcast-dashboard.json").read_bytes()
    boto3.client("s3", region_name="us-east-1").put_object(
        Bucket=BUCKET, Key=KEY, Body=data, ServerSideEncryption="AES256"
    )
    ingress = (ROOT / "k8s" / "grafana-ingress.yaml").read_bytes()
    boto3.client("s3", region_name="us-east-1").put_object(
        Bucket=BUCKET, Key=INGRESS_KEY, Body=ingress, ServerSideEncryption="AES256"
    )
    commands = [
        "set -eu",
        f"aws s3 cp s3://{BUCKET}/{KEY} /tmp/podcast-dashboard.json >/dev/null",
        f"aws s3 cp s3://{BUCKET}/{INGRESS_KEY} /tmp/grafana-ingress.yaml >/dev/null",
        "kubectl -n monitoring create configmap podcast-dashboard --from-file=/tmp/podcast-dashboard.json "
        "--dry-run=client -o yaml | kubectl apply -f -",
        "kubectl -n monitoring label configmap podcast-dashboard grafana_dashboard=1 --overwrite",
        "kubectl apply -f /tmp/grafana-ingress.yaml",
    ]
    ssm = boto3.client("ssm", region_name="us-east-1")
    command_id = ssm.send_command(
        InstanceIds=[SERVER], DocumentName="AWS-RunShellScript", Parameters={"commands": commands}
    )["Command"]["CommandId"]
    for _ in range(60):
        time.sleep(3)
        result = ssm.get_command_invocation(CommandId=command_id, InstanceId=SERVER)
        if result["Status"] in {"Success", "Failed", "Cancelled", "TimedOut"}:
            print(f"dashboard_status={result['Status']}")
            if result["Status"] != "Success":
                print(result["StandardErrorContent"][-500:])
                raise SystemExit(1)
            return
    raise SystemExit("dashboard deployment timed out")


if __name__ == "__main__":
    main()
