"""Create a Grafana administrator password in SSM and sync it to k3s."""

import argparse
import secrets
import string
import time

import boto3
from botocore.exceptions import ClientError

PREFIX = "dv-mandey-michaelbrya-1364"
SERVER = "i-067f484df4cbb63c7"
REGION = "us-east-1"
PATH = f"/{PREFIX}/grafana-admin"
NEXT_PATH = f"/{PREFIX}/grafana-admin-next"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--rotate", action="store_true")
    args = parser.parse_args()
    ssm = boto3.client("ssm", region_name=REGION)
    create_password = False
    try:
        ssm.get_parameter(Name=PATH, WithDecryption=True)
    except ClientError as exc:
        if exc.response["Error"]["Code"] != "ParameterNotFound":
            raise
        create_password = True
    if create_password or args.rotate:
        alphabet = string.ascii_letters + string.digits
        password = "".join(secrets.choice(alphabet) for _ in range(48))
        target = NEXT_PATH if args.rotate else PATH
        ssm.put_parameter(Name=target, Type="SecureString", Value=password, Overwrite=True)
        print("New Grafana password staged in SSM" if args.rotate else "Grafana password stored in SSM SecureString")

    source_path = NEXT_PATH if args.rotate else PATH
    commands = [
        "set -eu",
        f"password=$(aws ssm get-parameter --region {REGION} --name {source_path} "
        "--with-decryption --query Parameter.Value --output text)",
    ]
    if args.rotate:
        commands.append(
            'kubectl -n monitoring exec deployment/podcast-grafana -- grafana cli '
            '--homepath /usr/share/grafana admin reset-admin-password "$password" >/dev/null'
        )
    commands += [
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
            if args.rotate:
                ssm.put_parameter(Name=PATH, Type="SecureString", Value=password, Overwrite=True)
                ssm.delete_parameter(Name=NEXT_PATH)
                print("Grafana admin password rotated in service, Kubernetes Secret and SSM")
            return
    raise SystemExit("Grafana secret sync timed out")


if __name__ == "__main__":
    main()
