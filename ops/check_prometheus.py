"""Read Prometheus target health through the lab server."""

import time

import boto3

CODE = (
    "import json,urllib.request; "
    'x=json.load(urllib.request.urlopen("http://10.43.180.121/api/v1/targets")); '
    'print([(a["labels"].get("job"),a["health"],a["scrapeUrl"]) '
    'for a in x["data"]["activeTargets"]])'
)


def main() -> None:
    ssm = boto3.client("ssm", region_name="us-east-1")
    command_id = ssm.send_command(
        InstanceIds=["i-067f484df4cbb63c7"],
        DocumentName="AWS-RunShellScript",
        Parameters={"commands": [f"python3 -c '{CODE}'"]},
    )["Command"]["CommandId"]
    for _ in range(30):
        time.sleep(3)
        result = ssm.get_command_invocation(CommandId=command_id, InstanceId="i-067f484df4cbb63c7")
        if result["Status"] in {"Success", "Failed", "Cancelled", "TimedOut"}:
            print(f"status={result['Status']}")
            print(result["StandardOutputContent"])
            print(result["StandardErrorContent"])
            if result["Status"] != "Success":
                raise SystemExit(1)
            return
    raise SystemExit("target query timed out")


if __name__ == "__main__":
    main()
