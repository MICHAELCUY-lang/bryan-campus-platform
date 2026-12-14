"""Prove the deployed read-only and read-write MySQL roles are restricted."""

import time

import boto3

PREFIX = "dv-mandey-michaelbrya-1364"
SERVER = "i-067f484df4cbb63c7"
POD = f"{PREFIX}-mysql-0"


def main() -> None:
    commands = ["set -eu"]
    for var, name in [("admin", "mysql-admin"), ("rw", "mysql-app-rw"), ("ro", "mysql-app-ro")]:
        commands.append(
            f"{var}=$(aws ssm get-parameter --region us-east-1 --name /{PREFIX}/{name} "
            "--with-decryption --query Parameter.Value --output text)"
        )
    mysql = f"kubectl -n {PREFIX} exec {POD} -- env MYSQL_PWD="
    commands += [
        f'{mysql}"$ro" mysql -uapp_ro campus -e "SELECT COUNT(*) FROM episodes"',  # noqa: S608
        f'if {mysql}"$ro" mysql -uapp_ro campus -e '  # noqa: S608
        '"INSERT INTO episodes(title,description,podcast_title,created_at) '
        "VALUES ('denied','','',UTC_TIMESTAMP())\" >/dev/null 2>&1; "
        "then echo 'app_ro INSERT unexpectedly allowed'; exit 1; else echo 'app_ro INSERT denied'; fi",
        f'{mysql}"$admin" mysql -uadmin campus -e "CREATE TABLE IF NOT EXISTS permission_probe (id INT PRIMARY KEY)"',
        f'if {mysql}"$rw" mysql -uapp_rw campus -e '
        '"DROP TABLE permission_probe" >/dev/null 2>&1; '
        "then echo 'app_rw DROP unexpectedly allowed'; exit 1; else echo 'app_rw DROP denied'; fi",
        f'{mysql}"$admin" mysql -uadmin campus -e "DROP TABLE IF EXISTS permission_probe"',
        "unset admin rw ro",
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
            print(result["StandardOutputContent"][-1000:].encode("ascii", "replace").decode())
            print(result["StandardErrorContent"][-1000:].encode("ascii", "replace").decode())
            if result["Status"] != "Success":
                raise SystemExit(1)
            return
    raise SystemExit("role proof timed out")


if __name__ == "__main__":
    main()
