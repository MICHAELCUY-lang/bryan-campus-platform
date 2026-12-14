"""Cordon the worker and evict one app pod to test rescheduling."""

import time

import boto3

PREFIX = "dv-mandey-michaelbrya-1364"
SERVER = "i-067f484df4cbb63c7"


def main() -> None:
    commands = [
        "set -eu",
        "kubectl cordon podcast-agent",
        "trap 'kubectl uncordon podcast-agent' EXIT",
        f"pod=$(kubectl -n {PREFIX} get pods -l app=campus-app "
        "--field-selector spec.nodeName=podcast-agent -o jsonpath='{.items[0].metadata.name}')",
        'test -n "$pod"',
        'echo "evicting=$pod"',
        f'kubectl -n {PREFIX} delete pod "$pod" --wait=false',
        f"kubectl -n {PREFIX} rollout status deployment/{PREFIX}-app --timeout=120s",
        f"kubectl -n {PREFIX} get pods -l app=campus-app -o wide",
    ]
    ssm = boto3.client("ssm", region_name="us-east-1")
    command_id = ssm.send_command(
        InstanceIds=[SERVER], DocumentName="AWS-RunShellScript", Parameters={"commands": commands}, TimeoutSeconds=180
    )["Command"]["CommandId"]
    for _ in range(60):
        time.sleep(3)
        result = ssm.get_command_invocation(CommandId=command_id, InstanceId=SERVER)
        if result["Status"] in {"Success", "Failed", "Cancelled", "TimedOut"}:
            print(f"drill_status={result['Status']}")
            print(result["StandardOutputContent"][-1800:])
            if result["Status"] != "Success":
                print(result["StandardErrorContent"][-800:])
                raise SystemExit(1)
            return
    raise SystemExit("node drill timed out")


if __name__ == "__main__":
    main()
