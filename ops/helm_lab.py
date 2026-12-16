"""Apply a pinned Helm chart and values through SSM on the k3s server."""

import argparse
import time
from pathlib import Path

import boto3

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "dv-mandey-michaelbrya-1364"
SERVER = "i-067f484df4cbb63c7"
CHARTS = {
    "loki": ("grafana/loki", "7.7.0", "monitoring", "podcast-loki"),
    "alloy": ("grafana/alloy", "1.16.1", "monitoring", "podcast-alloy"),
    "prometheus": ("prometheus-community/prometheus", "31.2.0", "monitoring", "podcast-prom"),
    "grafana": ("grafana/grafana", "10.5.15", "monitoring", "podcast-grafana"),
    "mysql-exporter": (
        "prometheus-community/prometheus-mysql-exporter",
        "2.17.1",
        "monitoring",
        "podcast-mysql-exporter",
    ),
}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("component", choices=CHARTS)
    args = parser.parse_args()
    chart, version, namespace, release = CHARTS[args.component]
    filename = f"{args.component}-values.yaml"
    data = (ROOT / "deploy" / "k8s" / filename).read_bytes()
    if args.component == "grafana":
        ec2 = boto3.client("ec2", region_name="us-east-1")
        instance = ec2.describe_instances(InstanceIds=[SERVER])["Reservations"][0]["Instances"][0]
        public_ip = instance["PublicIpAddress"]
        data = data.replace(b"REPLACE_PUBLIC_IP", public_ip.encode())
    bucket = f"{PREFIX}-backups"
    key = f"deploy/helm/{filename}"
    boto3.client("s3", region_name="us-east-1").put_object(
        Bucket=bucket, Key=key, Body=data, ServerSideEncryption="AES256"
    )
    commands = [
        "set -eu",
        f"aws s3 cp s3://{bucket}/{key} /tmp/{filename} >/dev/null",
        f"KUBECONFIG=/etc/rancher/k3s/k3s.yaml helm upgrade --install {release} "
        f"{chart} --version {version} -n {namespace} --create-namespace -f /tmp/{filename} --wait --timeout 6m",
    ]
    ssm = boto3.client("ssm", region_name="us-east-1")
    command_id = ssm.send_command(
        InstanceIds=[SERVER], DocumentName="AWS-RunShellScript", Parameters={"commands": commands}, TimeoutSeconds=600
    )["Command"]["CommandId"]
    print(f"command_id={command_id}", flush=True)
    for _ in range(120):
        time.sleep(3)
        result = ssm.get_command_invocation(CommandId=command_id, InstanceId=SERVER)
        if result["Status"] in {"Success", "Failed", "Cancelled", "TimedOut"}:
            print(f"status={result['Status']}")
            print(result["StandardOutputContent"][-1800:].encode("ascii", "replace").decode())
            print(result["StandardErrorContent"][-1800:].encode("ascii", "replace").decode())
            if result["Status"] != "Success":
                raise SystemExit(1)
            return
    raise SystemExit("helm command timed out")


if __name__ == "__main__":
    main()
