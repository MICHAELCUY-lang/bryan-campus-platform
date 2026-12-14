"""Create the MySQL schema and least-privilege roles using SSM-held passwords."""

import time
from pathlib import Path

import boto3

PREFIX = "dv-mandey-michaelbrya-1364"
BUCKET = f"{PREFIX}-backups"
SERVER = "i-067f484df4cbb63c7"
POD = f"{PREFIX}-mysql-0"
REGION = "us-east-1"


def main() -> None:
    schema = (Path(__file__).resolve().parents[1] / "app" / "sql" / "mysql_schema.sql").read_bytes()
    boto3.client("s3", region_name=REGION).put_object(
        Bucket=BUCKET, Key="deploy/mysql_schema.sql", Body=schema, ServerSideEncryption="AES256"
    )
    commands = [
        "set -eu",
        f"kubectl -n {PREFIX} rollout status statefulset/{PREFIX}-mysql --timeout=300s",
        f"aws s3 cp s3://{BUCKET}/deploy/mysql_schema.sql /tmp/podcast-mysql-schema.sql >/dev/null",
    ]
    for var, name in [
        ("root", "mysql-root"),
        ("admin", "mysql-admin"),
        ("rw", "mysql-app-rw"),
        ("ro", "mysql-app-ro"),
        ("backup", "mysql-backup"),
    ]:
        commands.append(
            f"{var}=$(aws ssm get-parameter --region {REGION} --name /{PREFIX}/{name} "
            "--with-decryption --query Parameter.Value --output text)"
        )
    prefix = f'kubectl -n {PREFIX} exec {POD} -- env MYSQL_PWD="$root" mysql -uroot'
    commands += [
        f'kubectl -n {PREFIX} exec -i {POD} -- env MYSQL_PWD="$root" mysql -uroot < /tmp/podcast-mysql-schema.sql',
        f"{prefix} -e \"INSTALL COMPONENT 'file://component_validate_password'\"",
        f"{prefix} -e \"SET PERSIST validate_password.length=13; SET PERSIST validate_password.policy='LOW'\"",
        f"{prefix} -e \"CREATE USER IF NOT EXISTS 'admin'@'%' IDENTIFIED BY '$admin'; "
        "CREATE USER IF NOT EXISTS 'app_rw'@'%' IDENTIFIED BY '$rw'; "
        "CREATE USER IF NOT EXISTS 'app_ro'@'%' IDENTIFIED BY '$ro'; "
        "CREATE USER IF NOT EXISTS 'backup'@'%' IDENTIFIED BY '$backup'" + '"',
        f"{prefix} -e \"GRANT ALL PRIVILEGES ON campus.* TO 'admin'@'%'; "
        "GRANT SELECT, INSERT, UPDATE, DELETE ON campus.* TO 'app_rw'@'%'; "
        "GRANT SELECT ON campus.* TO 'app_ro'@'%'; "
        "GRANT SELECT, SHOW VIEW, TRIGGER ON campus.* TO 'backup'@'%'; FLUSH PRIVILEGES" + '"',
        "unset root admin rw ro backup",
        f"kubectl -n {PREFIX} exec {POD} -- mysqladmin ping -h 127.0.0.1 --silent",
    ]
    ssm = boto3.client("ssm", region_name=REGION)
    command_id = ssm.send_command(
        InstanceIds=[SERVER], DocumentName="AWS-RunShellScript", Parameters={"commands": commands}, TimeoutSeconds=600
    )["Command"]["CommandId"]
    print(f"command_id={command_id}", flush=True)
    for _ in range(120):
        time.sleep(3)
        result = ssm.get_command_invocation(CommandId=command_id, InstanceId=SERVER)
        if result["Status"] in {"Success", "Failed", "Cancelled", "TimedOut"}:
            print(f"status={result['Status']}")
            print(result["StandardOutputContent"][-1500:].encode("ascii", "replace").decode())
            print(result["StandardErrorContent"][-1500:].encode("ascii", "replace").decode())
            if result["Status"] != "Success":
                raise SystemExit(1)
            return
    raise SystemExit("database initialization timed out")


if __name__ == "__main__":
    main()
