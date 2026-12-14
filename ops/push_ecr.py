"""Authenticate to ECR with the current short-lived AWS session and push a SHA tag."""

import argparse
import base64
import shutil
import subprocess

import boto3


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("tag")
    args = parser.parse_args()
    repository = "470415945184.dkr.ecr.us-east-1.amazonaws.com/dv-mandey-michaelbrya-1364-app"
    authorization = boto3.client("ecr", region_name="us-east-1").get_authorization_token()["authorizationData"][0]
    username, password = base64.b64decode(authorization["authorizationToken"]).decode().split(":", 1)
    docker = shutil.which("docker")
    if docker is None:
        raise SystemExit("docker executable not found")
    subprocess.run(  # noqa: S603
        [docker, "login", "--username", username, "--password-stdin", authorization["proxyEndpoint"]],
        input=password,
        text=True,
        check=True,
        capture_output=True,
    )
    subprocess.run([docker, "push", f"{repository}:{args.tag}"], check=True)  # noqa: S603


if __name__ == "__main__":
    main()
