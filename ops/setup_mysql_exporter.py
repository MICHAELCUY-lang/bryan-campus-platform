"""Sync the existing MySQL read-only password to the monitoring namespace."""

import time

import boto3

PREFIX = "dv-mandey-michaelbrya-1364"
SERVER = "i-067f484df4cbb63c7"


def main() -> None:
    commands = [
        "set -eu",
        f"password=$(aws ssm get-parameter --region us-east-1 --name /{PREFIX}/mysql-app-ro "
        "--with-decryption --query Parameter.Value --output text)",
        "kubectl -n monitoring create secret generic podcast-mysql-exporter-password "
        '--from-literal=password="$password" --dry-run=client -o yaml | kubectl apply -f -',
        "unset password",
    ]
    ssm = boto3.client("ssm", region_name="us-east-1")
    command_id = ssm.send_command(
        InstanceIds=[SERVER], DocumentName="AWS-RunShellScript", Parameters={"commands": commands}
    )["Command"]["CommandId"]
    for _ in range(30):
        time.sleep(3)
        result = ssm.get_command_invocation(CommandId=command_id, InstanceId=SERVER)
        if result["Status"] in {"Success", "Failed", "Cancelled", "TimedOut"}:
            print(f"sync_status={result['Status']}")
            if result["Status"] != "Success":
                print(result["StandardErrorContent"][-500:])
                raise SystemExit(1)
            return
    raise SystemExit("exporter secret sync timed out")


if __name__ == "__main__":
    main()
