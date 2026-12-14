"""Restore a named S3 MySQL dump through the SSM-managed k3s server."""

import argparse
import time

import boto3

PREFIX = "dv-mandey-michaelbrya-1364"
SERVER = "i-067f484df4cbb63c7"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("key")
    args = parser.parse_args()
    if not args.key.startswith("mysql/") or not args.key.endswith(".sql") or ".." in args.key:
        raise SystemExit("expected an S3 key under mysql/ ending in .sql")
    commands = [
        "set -eu",
        f"aws s3 cp s3://{PREFIX}-backups/{args.key} /tmp/podcast-restore.sql >/dev/null",
        "test -s /tmp/podcast-restore.sql",
        f"admin=$(aws ssm get-parameter --region us-east-1 --name /{PREFIX}/mysql-admin "
        "--with-decryption --query Parameter.Value --output text)",
        f"kubectl -n {PREFIX} exec -i {PREFIX}-mysql-0 -- "
        'env MYSQL_PWD="$admin" mysql -uadmin campus < /tmp/podcast-restore.sql',
        "unset admin",
    ]
    ssm = boto3.client("ssm", region_name="us-east-1")
    command_id = ssm.send_command(
        InstanceIds=[SERVER], DocumentName="AWS-RunShellScript", Parameters={"commands": commands}
    )["Command"]["CommandId"]
    print(f"command_id={command_id}", flush=True)
    for _ in range(60):
        time.sleep(3)
        result = ssm.get_command_invocation(CommandId=command_id, InstanceId=SERVER)
        if result["Status"] in {"Success", "Failed", "Cancelled", "TimedOut"}:
            print(f"status={result['Status']}")
            print(result["StandardErrorContent"][-1000:].encode("ascii", "replace").decode())
            if result["Status"] != "Success":
                raise SystemExit(1)
            return
    raise SystemExit("restore timed out")


if __name__ == "__main__":
    main()
