"""Resume k3s bootstrap through SSM after an interrupted cloud-init run."""

import argparse
import time

import boto3

PREFIX = "dv-mandey-michaelbrya-1364"
REGION = "us-east-1"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("role", choices=["server", "agent"])
    parser.add_argument("instance_id")
    parser.add_argument("--server-private-ip", default="10.137.6.153")
    args = parser.parse_args()

    common = [
        "set -eu",
        "apt-get install -y curl unzip >/dev/null",
        "curl -fsSL https://awscli.amazonaws.com/awscli-exe-linux-x86_64.zip -o /tmp/awscliv2.zip",
        "unzip -qo /tmp/awscliv2.zip -d /tmp",
        "test -x /usr/local/bin/aws || /tmp/aws/install",
    ]
    parameter = f"/{PREFIX}/k3s-token"
    if args.role == "server":
        commands = common + [
            "curl -sfL https://get.k3s.io | sh -s - server --node-name podcast-server --write-kubeconfig-mode 600",
            f"aws ssm put-parameter --region {REGION} --name {parameter} --type SecureString "
            '--value "$(cat /var/lib/rancher/k3s/server/node-token)" --overwrite >/dev/null',
            "systemctl is-active k3s",
        ]
    else:
        commands = common + [
            f"token=$(aws ssm get-parameter --region {REGION} --name {parameter} "
            "--with-decryption --query Parameter.Value --output text)",
            f"curl -sfL https://get.k3s.io | K3S_URL=https://{args.server_private_ip}:6443 "
            'K3S_TOKEN="$token" sh -s - agent --node-name podcast-agent',
            "unset token",
            "systemctl is-active k3s-agent",
        ]

    ssm = boto3.client("ssm", region_name=REGION)
    command_id = ssm.send_command(
        InstanceIds=[args.instance_id],
        DocumentName="AWS-RunShellScript",
        Parameters={"commands": commands},
        TimeoutSeconds=1200,
    )["Command"]["CommandId"]
    print(f"command_id={command_id}", flush=True)
    for _ in range(120):
        time.sleep(5)
        result = ssm.get_command_invocation(CommandId=command_id, InstanceId=args.instance_id)
        if result["Status"] in {"Success", "Failed", "Cancelled", "TimedOut"}:
            print(f"status={result['Status']}", flush=True)
            print(result["StandardOutputContent"][-1200:].encode("ascii", "replace").decode(), flush=True)
            print(result["StandardErrorContent"][-1200:].encode("ascii", "replace").decode(), flush=True)
            if result["Status"] != "Success":
                raise SystemExit(1)
            return
    raise SystemExit("bootstrap command did not finish in 10 minutes")


if __name__ == "__main__":
    main()
