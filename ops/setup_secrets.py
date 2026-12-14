"""Initialize SSM SecureStrings and sync them to the k3s namespace."""

import secrets
import string
import time

import boto3
from botocore.exceptions import ClientError

PREFIX = "dv-mandey-michaelbrya-1364"
NAMESPACE = PREFIX
SERVER = "i-067f484df4cbb63c7"
REGION = "us-east-1"


def main() -> None:
    ssm = boto3.client("ssm", region_name=REGION)
    names = ["app-secret-key", "mysql-root", "mysql-admin", "mysql-app-rw", "mysql-app-ro", "mysql-backup"]
    for name in names:
        path = f"/{PREFIX}/{name}"
        try:
            value = ssm.get_parameter(Name=path, WithDecryption=True)["Parameter"]["Value"]
            if value != "REPLACE_OUTSIDE_TERRAFORM":
                continue
        except ClientError as exc:
            if exc.response["Error"]["Code"] != "ParameterNotFound":
                raise
        alphabet = string.ascii_letters + string.digits
        value = "".join(secrets.choice(alphabet) for _ in range(48))
        ssm.put_parameter(Name=path, Type="SecureString", Value=value, Overwrite=True)
        print(f"initialized {path}")

    commands = ["set -eu", f"ns={NAMESPACE}"]
    for name in names:
        shell_name = name.replace("-", "_")
        commands.append(
            f"{shell_name}=$(aws ssm get-parameter --region {REGION} --name /{PREFIX}/{name} "
            "--with-decryption --query Parameter.Value --output text)"
        )
    commands += [
        'kubectl -n "$ns" create secret generic '
        f"{PREFIX}-app-secrets "
        '--from-literal=SECRET_KEY="$app_secret_key" '
        '--from-literal=DB_PASSWORD="$mysql_app_rw" '
        '--from-literal=MYSQL_ROOT_PASSWORD="$mysql_root" '
        '--from-literal=BACKUP_PASSWORD="$mysql_backup" '
        "--dry-run=client -o yaml | kubectl apply -f -",
        "unset app_secret_key mysql_root mysql_admin mysql_app_rw mysql_app_ro mysql_backup",
        f"ecr_password=$(aws ecr get-login-password --region {REGION})",
        'kubectl -n "$ns" create secret docker-registry '
        f"{PREFIX}-ecr "
        f"--docker-server=470415945184.dkr.ecr.{REGION}.amazonaws.com "
        '--docker-username=AWS --docker-password="$ecr_password" '
        "--dry-run=client -o yaml | kubectl apply -f -",
        "unset ecr_password",
    ]
    command_id = ssm.send_command(
        InstanceIds=[SERVER], DocumentName="AWS-RunShellScript", Parameters={"commands": commands}
    )["Command"]["CommandId"]
    for _ in range(60):
        time.sleep(3)
        result = ssm.get_command_invocation(CommandId=command_id, InstanceId=SERVER)
        if result["Status"] in {"Success", "Failed", "Cancelled", "TimedOut"}:
            print(f"sync_status={result['Status']}")
            print(result["StandardOutputContent"][-500:])
            print(result["StandardErrorContent"][-500:])
            if result["Status"] != "Success":
                raise SystemExit(1)
            return
    raise SystemExit("secret sync timed out")


if __name__ == "__main__":
    main()
