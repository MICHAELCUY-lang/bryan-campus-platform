"""Check Grafana health and imported dashboard without printing credentials."""

import json
import time

import boto3

PREFIX = "dv-mandey-michaelbrya-1364"
SERVER = "i-067f484df4cbb63c7"


def main() -> None:
    commands = [
        "set -eu",
        f"password=$(aws ssm get-parameter --region us-east-1 --name /{PREFIX}/grafana-admin "
        "--with-decryption --query Parameter.Value --output text)",
        "service_ip=$(kubectl -n monitoring get svc podcast-grafana -o jsonpath='{.spec.clusterIP}')",
        'curl -fsS -u "admin:$password" "http://$service_ip/grafana/api/dashboards/uid/podcast-operations"',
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
            if result["Status"] != "Success":
                print(result["StandardErrorContent"][-500:])
                raise SystemExit(1)
            dashboard = json.loads(result["StandardOutputContent"])["dashboard"]
            print(f"title={dashboard['title']} uid={dashboard['uid']} panels={len(dashboard['panels'])}")
            return
    raise SystemExit("Grafana verification timed out")


if __name__ == "__main__":
    main()
