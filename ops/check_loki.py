"""Query a request ID in the Loki log stream through SSM."""

import argparse
import json
import time
from urllib.parse import urlencode

import boto3

SERVER = "i-067f484df4cbb63c7"
NAMESPACE = "dv-mandey-michaelbrya-1364"
LOKI = "http://10.43.108.51/loki/api/v1/query_range"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("request_id")
    args = parser.parse_args()
    query = f'{{namespace="{NAMESPACE}"}} |= "{args.request_id}"'
    url = f"{LOKI}?{urlencode({'query': query, 'limit': '10'})}"
    ssm = boto3.client("ssm", region_name="us-east-1")
    command_id = ssm.send_command(
        InstanceIds=[SERVER], DocumentName="AWS-RunShellScript", Parameters={"commands": [f"curl -fsS '{url}'"]}
    )["Command"]["CommandId"]
    for _ in range(30):
        time.sleep(3)
        result = ssm.get_command_invocation(CommandId=command_id, InstanceId=SERVER)
        if result["Status"] in {"Success", "Failed", "Cancelled", "TimedOut"}:
            if result["Status"] != "Success":
                print(result["StandardErrorContent"][-500:])
                raise SystemExit(1)
            data = json.loads(result["StandardOutputContent"])
            streams = data["data"]["result"]
            entries = sum(len(stream["values"]) for stream in streams)
            print(f"loki_status={data['status']} streams={len(streams)} entries={entries}")
            for stream in streams:
                for _, line in stream["values"]:
                    print(line[:500])
            return
    raise SystemExit("Loki query timed out")


if __name__ == "__main__":
    main()
