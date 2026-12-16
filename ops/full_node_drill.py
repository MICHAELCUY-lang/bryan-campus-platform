"""Drain the public k3s server, probe the app, and restore scheduling."""

import time
from urllib.error import URLError
from urllib.request import urlopen

import boto3

REGION = "us-east-1"
SERVER = "i-067f484df4cbb63c7"
PREFIX = "dv-mandey-michaelbrya-1364"


def main() -> None:
    ec2 = boto3.client("ec2", region_name=REGION)
    ssm = boto3.client("ssm", region_name=REGION)
    ip = ec2.describe_instances(InstanceIds=[SERVER])["Reservations"][0]["Instances"][0]["PublicIpAddress"]
    commands = [
        "set -eu",
        "kubectl cordon podcast-server",
        "trap 'kubectl uncordon podcast-server' EXIT",
        "kubectl drain podcast-server --ignore-daemonsets --delete-emptydir-data --force --timeout=180s",
        "echo node_drained=true",
        f"kubectl -n {PREFIX} get pods -l app=campus-app -o wide",
        "sleep 30",
        "kubectl uncordon podcast-server",
        "trap - EXIT",
        f"kubectl -n {PREFIX} rollout status deployment/{PREFIX}-app --timeout=180s",
        "kubectl -n kube-system rollout status deployment/traefik --timeout=180s",
        "kubectl -n monitoring rollout status deployment/podcast-grafana --timeout=180s",
        "kubectl get nodes",
    ]
    command_id = ssm.send_command(
        InstanceIds=[SERVER],
        DocumentName="AWS-RunShellScript",
        Parameters={"commands": commands},
        TimeoutSeconds=600,
    )["Command"]["CommandId"]
    print(f"command_id={command_id}", flush=True)
    ok = 0
    failed = 0
    final = None
    for attempt in range(240):
        try:
            with urlopen(f"http://{ip}/readyz", timeout=2) as response:  # noqa: S310
                if response.status == 200 and b'"db":true' in response.read():
                    ok += 1
                else:
                    failed += 1
        except (OSError, URLError):
            failed += 1
        if attempt % 5 == 0:
            try:
                final = ssm.get_command_invocation(CommandId=command_id, InstanceId=SERVER)
            except ssm.exceptions.InvocationDoesNotExist:
                final = None
            if final and final["Status"] in {"Success", "Failed", "Cancelled", "TimedOut"}:
                break
        time.sleep(2)
    print(f"readyz_success={ok} readyz_failures={failed}", flush=True)
    if final:
        print(f"drain_status={final['Status']}")
        print(final["StandardOutputContent"][-4000:])
        if final["Status"] != "Success":
            print(final["StandardErrorContent"][-1200:])
            raise SystemExit(1)
    else:
        raise SystemExit("drain command did not finish; check node and uncordon if needed")
    if failed:
        raise SystemExit(f"public readiness failed {failed} times during the node drain")


if __name__ == "__main__":
    main()
