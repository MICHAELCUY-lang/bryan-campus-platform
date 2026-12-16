"""Refresh ECR access, roll out a published image, and smoke-test the app."""

import json
import os
import re
import time
import tomllib
from pathlib import Path
from urllib.error import URLError
from urllib.request import urlopen

import boto3

REGION = "us-east-1"
PREFIX = "dv-mandey-michaelbrya-1364"
SERVER = "i-067f484df4cbb63c7"
ACCOUNT = "470415945184"
ROOT = Path(__file__).resolve().parents[1]


def release_metadata(tag: str) -> tuple[str, str]:
    if re.fullmatch(r"[0-9a-f]{40}", tag):
        version = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"]
        return version, tag
    if not re.fullmatch(r"v\d+\.\d+\.\d+", tag):
        raise SystemExit("Image tag must be a git SHA or SemVer release")
    ecr = boto3.client("ecr", region_name=REGION)
    image = ecr.describe_images(repositoryName=f"{PREFIX}-app", imageIds=[{"imageTag": tag}])["imageDetails"][0]
    sha = next((value for value in image["imageTags"] if re.fullmatch(r"[0-9a-f]{40}", value)), None)
    if sha is None:
        raise SystemExit("Release image is missing its source SHA tag")
    return tag[1:], sha


def main() -> None:
    tag = os.environ["IMAGE_TAG"]
    version, sha = release_metadata(tag)
    image = f"{ACCOUNT}.dkr.ecr.{REGION}.amazonaws.com/{PREFIX}-app:{tag}"
    config_patch = json.dumps({"data": {"APP_VERSION": version, "GIT_SHA": sha}}, separators=(",", ":"))
    commands = [
        "set -eu",
        f"password=$(aws ecr get-login-password --region {REGION})",
        f"kubectl -n {PREFIX} create secret docker-registry {PREFIX}-ecr "
        f"--docker-server={ACCOUNT}.dkr.ecr.{REGION}.amazonaws.com "
        '--docker-username=AWS --docker-password="$password" '
        "--dry-run=client -o yaml | kubectl apply -f -",
        "unset password",
        f"kubectl -n {PREFIX} patch configmap {PREFIX}-app-config --type merge -p '{config_patch}'",
        f"kubectl -n {PREFIX} set image deployment/{PREFIX}-app app={image}",
        f"kubectl -n {PREFIX} rollout status deployment/{PREFIX}-app --timeout=180s",
    ]
    ssm = boto3.client("ssm", region_name=REGION)
    command_id = ssm.send_command(
        InstanceIds=[SERVER], DocumentName="AWS-RunShellScript", Parameters={"commands": commands}, TimeoutSeconds=300
    )["Command"]["CommandId"]
    print(f"ssm_command_id={command_id}", flush=True)
    print(f"release_version={version} source_sha={sha}", flush=True)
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
