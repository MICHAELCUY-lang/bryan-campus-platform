"""Transfer non-secret manifests to the lab server and apply them over SSM."""

import argparse
import time
from pathlib import Path

import boto3

ROOT = Path(__file__).resolve().parents[1]
PREFIX = "dv-mandey-michaelbrya-1364"
BUCKET = f"{PREFIX}-backups"
SERVER = "i-067f484df4cbb63c7"
REGION = "us-east-1"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("phase", choices=["base", "mysql", "app"])
    parser.add_argument("--tag", default="9c863cb")
    args = parser.parse_args()
    manifests = {
        "base": ["namespace.yaml", "configmap.yaml", "traefik-ha.yaml"],
        "mysql": ["mysql.yaml"],
        "app": ["deployment.yaml", "service.yaml", "ingress.yaml", "hpa.yaml", "backup-cronjob.yaml"],
    }[args.phase]
    s3 = boto3.client("s3", region_name=REGION)
    commands = ["set -eu", "mkdir -p /tmp/podcast-manifests"]
    for filename in manifests:
        body = (ROOT / "k8s" / filename).read_text(encoding="utf-8")
        body = body.replace(
            "REPLACE_REGISTRY/dv-mandey-michaelbrya-1364-app:REPLACE_GIT_SHA",
            f"470415945184.dkr.ecr.{REGION}.amazonaws.com/{PREFIX}-app:{args.tag}",
        )
        key = f"deploy/{args.tag}/{filename}"
        s3.put_object(Bucket=BUCKET, Key=key, Body=body.encode(), ServerSideEncryption="AES256")
        commands.append(f"aws s3 cp s3://{BUCKET}/{key} /tmp/podcast-manifests/{filename} >/dev/null")
        commands.append(f"kubectl apply -f /tmp/podcast-manifests/{filename}")
    ssm = boto3.client("ssm", region_name=REGION)
    command_id = ssm.send_command(
        InstanceIds=[SERVER], DocumentName="AWS-RunShellScript", Parameters={"commands": commands}
    )["Command"]["CommandId"]
    print(f"command_id={command_id}", flush=True)
    for _ in range(60):
        time.sleep(3)
        result = ssm.get_command_invocation(CommandId=command_id, InstanceId=SERVER)
        if result["Status"] in {"Success", "Failed", "Cancelled", "TimedOut"}:
            print(f"status={result['Status']}")
            print(result["StandardOutputContent"][-1500:].encode("ascii", "replace").decode())
            print(result["StandardErrorContent"][-1500:].encode("ascii", "replace").decode())
            if result["Status"] != "Success":
                raise SystemExit(1)
            return
    raise SystemExit("deployment command timed out")


if __name__ == "__main__":
    main()
