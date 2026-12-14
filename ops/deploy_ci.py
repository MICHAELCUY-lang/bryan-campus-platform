"""Refresh ECR access, roll out a published image, and smoke-test the app."""

import os
import time
from urllib.error import URLError
from urllib.request import urlopen

import boto3

REGION = "us-east-1"
PREFIX = "dv-mandey-michaelbrya-1364"
SERVER = "i-067f484df4cbb63c7"
ACCOUNT = "470415945184"


def main() -> None:
    tag = os.environ["IMAGE_TAG"]
    image = f"{ACCOUNT}.dkr.ecr.{REGION}.amazonaws.com/{PREFIX}-app:{tag}"
    commands = [
        "set -eu",
        f"password=$(aws ecr get-login-password --region {REGION})",
        f"kubectl -n {PREFIX} create secret docker-registry {PREFIX}-ecr "
        f"--docker-server={ACCOUNT}.dkr.ecr.{REGION}.amazonaws.com "
        '--docker-username=AWS --docker-password="$password" '
        "--dry-run=client -o yaml | kubectl apply -f -",
        "unset password",
        f"kubectl -n {PREFIX} set image deployment/{PREFIX}-app app={image}",
        f"kubectl -n {PREFIX} rollout status deployment/{PREFIX}-app --timeout=180s",
    ]
    ssm = boto3.client("ssm", region_name=REGION)
    command_id = ssm.send_command(
        InstanceIds=[SERVER], DocumentName="AWS-RunShellScript", Parameters={"commands": commands}, TimeoutSeconds=300
    )["Command"]["CommandId"]
    print(f"ssm_command_id={command_id}", flush=True)
    for _ in range(90):
        time.sleep(3)
        result = ssm.get_command_invocation(CommandId=command_id, InstanceId=SERVER)
        if result["Status"] in {"Success", "Failed", "Cancelled", "TimedOut"}:
            print(f"rollout_status={result['Status']}")
            if result["Status"] != "Success":
                print(result["StandardErrorContent"][-1000:])
                raise SystemExit(1)
            break
    else:
        raise SystemExit("rollout timed out")

    ec2 = boto3.client("ec2", region_name=REGION)
    instance = ec2.describe_instances(InstanceIds=[SERVER])["Reservations"][0]["Instances"][0]
    ip = instance["PublicIpAddress"]
    for attempt in range(1, 7):
        try:
            with urlopen(f"http://{ip}/readyz", timeout=10) as response:  # noqa: S310
                body = response.read().decode()
                print(f"smoke_attempt={attempt} status={response.status} body={body}", flush=True)
                if response.status == 200 and '"ready":true' in body:
                    return
        except (OSError, URLError) as exc:
            print(f"smoke_attempt={attempt} error={type(exc).__name__}", flush=True)
        time.sleep(10)
    raise SystemExit("smoke test failed after six attempts")


if __name__ == "__main__":
    main()
