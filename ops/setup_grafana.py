"""Create a Grafana administrator password in SSM and sync it to k3s."""

import secrets
import string
import time

import boto3
from botocore.exceptions import ClientError

PREFIX = "dv-mandey-michaelbrya-1364"
SERVER = "i-067f484df4cbb63c7"
REGION = "us-east-1"
PATH = f"/{PREFIX}/grafana-admin"


def main() -> None:
    ssm = boto3.client("ssm", region_name=REGION)
    try:
        ssm.get_parameter(Name=PATH, WithDecryption=True)
    except ClientError as exc:
        if exc.response["Error"]["Code"] != "ParameterNotFound":
            raise
        alphabet = string.ascii_letters + string.digits
        password = "".join(secrets.choice(alphabet) for _ in range(48))
        ssm.put_parameter(Name=PATH, Type="SecureString", Value=password)
        print("Grafana password stored in SSM SecureString")

    commands = [
        "set -eu",
        f"password=$(aws ssm get-parameter --region {REGION} --name {PATH} "
        "--with-decryption --query Parameter.Value --output text)",
        "kubectl -n monitoring create secret generic podcast-grafana-admin --from-literal=admin-user=admin "
        '--from-literal=admin-password="$password" --dry-run=client -o yaml | kubectl apply -f -',
        "unset password",
    ]
    command_id = ssm.send_command(
        InstanceIds=[SERVER], DocumentName="AWS-RunShellScript", Parameters={"commands": commands}
    )["Command"]["CommandId"]
    for _ in range(60):
        time.sleep(3)
        result = ssm.get_command_invocation(CommandId=command_id, InstanceId=SERVER)
        if result["Status"] in {"Success", "Failed", "Cancelled", "TimedOut"}:
            print(f"sync_status={result['Status']}")
            if result["Status"] != "Success":
                print(result["StandardErrorContent"][-500:])
                raise SystemExit(1)
            return
    raise SystemExit("Grafana secret sync timed out")


if __name__ == "__main__":
    main()
