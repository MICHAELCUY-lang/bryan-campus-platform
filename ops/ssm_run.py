"""Run an operational command on a Learner Lab instance without SSH keys."""

import argparse
import time

import boto3


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("instance_id")
    parser.add_argument("command", nargs="+")
    args = parser.parse_args()
    client = boto3.client("ssm", region_name="us-east-1")
    command_id = client.send_command(
        InstanceIds=[args.instance_id],
        DocumentName="AWS-RunShellScript",
        Parameters={"commands": [" ".join(args.command)]},
        TimeoutSeconds=600,
    )["Command"]["CommandId"]
    print(f"command_id={command_id}", flush=True)
    for _ in range(120):
        time.sleep(3)
        result = client.get_command_invocation(CommandId=command_id, InstanceId=args.instance_id)
        if result["Status"] in {"Success", "Failed", "Cancelled", "TimedOut"}:
            print(f"status={result['Status']}")
            for stream in ("StandardOutputContent", "StandardErrorContent"):
                print(result[stream].encode("ascii", "replace").decode())
            if result["Status"] != "Success":
                raise SystemExit(1)
            return
    raise SystemExit("command timed out")


if __name__ == "__main__":
    main()
