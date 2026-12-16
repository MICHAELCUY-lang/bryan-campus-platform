"""Rotate MySQL app_rw through SSM with MySQL dual-password rollover."""

import secrets
import string
import time
from urllib.error import URLError
from urllib.request import urlopen

import boto3
from setup_secrets import main as sync_kubernetes_secrets

PREFIX = "dv-mandey-michaelbrya-1364"
SERVER = "i-067f484df4cbb63c7"
REGION = "us-east-1"
CURRENT = f"/{PREFIX}/mysql-app-rw"
STAGED = f"/{PREFIX}/mysql-app-rw-next"
POD = f"{PREFIX}-mysql-0"


def remote(commands: list[str]) -> None:
    ssm = boto3.client("ssm", region_name=REGION)
    command_id = ssm.send_command(
        InstanceIds=[SERVER], DocumentName="AWS-RunShellScript", Parameters={"commands": ["set -eu", *commands]}
    )["Command"]["CommandId"]
    for _ in range(60):
        time.sleep(3)
        result = ssm.get_command_invocation(CommandId=command_id, InstanceId=SERVER)
        if result["Status"] in {"Success", "Failed", "Cancelled", "TimedOut"}:
            print(f"remote_status={result['Status']} command_id={command_id}", flush=True)
            if result["Status"] != "Success":
                raise SystemExit("remote rotation command failed; inspect SSM status without printing secrets")
            return
    raise SystemExit("remote rotation command timed out")


def database_command(sql: str) -> list[str]:
    return [
        f"root=$(aws ssm get-parameter --region {REGION} --name /{PREFIX}/mysql-root "
        "--with-decryption --query Parameter.Value --output text)",
        f'kubectl -n {PREFIX} exec {POD} -- env MYSQL_PWD="$root" mysql -uroot -e "{sql}" >/dev/null',
        "unset root",
    ]


def smoke() -> None:
    ec2 = boto3.client("ec2", region_name=REGION)
    ip = ec2.describe_instances(InstanceIds=[SERVER])["Reservations"][0]["Instances"][0]["PublicIpAddress"]
    for attempt in range(1, 7):
        try:
            with urlopen(f"http://{ip}/readyz", timeout=10) as response:  # noqa: S310
                body = response.read().decode()
                if response.status == 200 and '"db":true' in body:
                    print(f"smoke_attempt={attempt} db_ready=true")
                    return
        except (OSError, URLError):
            pass
        time.sleep(5)
    raise SystemExit("database readiness did not recover after password rotation")


def main() -> None:
    ssm = boto3.client("ssm", region_name=REGION)
    old = ssm.get_parameter(Name=CURRENT, WithDecryption=True)["Parameter"]["Value"]
    alphabet = string.ascii_letters + string.digits
    new = "".join(secrets.choice(alphabet) for _ in range(48))
    ssm.put_parameter(Name=STAGED, Type="SecureString", Value=new, Overwrite=True)
    changed_main = False
    try:
        remote(
            [
                f"next_password=$(aws ssm get-parameter --region {REGION} --name {STAGED} "
                "--with-decryption --query Parameter.Value --output text)",
                *database_command("ALTER USER 'app_rw'@'%' IDENTIFIED BY '$next_password' RETAIN CURRENT PASSWORD"),
                "unset next_password",
            ]
        )
        ssm.put_parameter(Name=CURRENT, Type="SecureString", Value=new, Overwrite=True)
        changed_main = True
        sync_kubernetes_secrets()
        remote(
            [
                f"kubectl -n {PREFIX} rollout restart deployment/{PREFIX}-app",
                f"kubectl -n {PREFIX} rollout status deployment/{PREFIX}-app --timeout=180s",
            ]
        )
        smoke()
        remote(database_command("ALTER USER 'app_rw'@'%' DISCARD OLD PASSWORD"))
        print("rotation complete: new SSM value, Kubernetes Secret and app pods verified")
    except BaseException:
        if changed_main:
            ssm.put_parameter(Name=CURRENT, Type="SecureString", Value=old, Overwrite=True)
            sync_kubernetes_secrets()
            remote(
                [
                    f"kubectl -n {PREFIX} rollout restart deployment/{PREFIX}-app",
                    f"kubectl -n {PREFIX} rollout status deployment/{PREFIX}-app --timeout=180s",
                ]
            )
        raise
    finally:
        ssm.delete_parameter(Name=STAGED)


if __name__ == "__main__":
    main()
