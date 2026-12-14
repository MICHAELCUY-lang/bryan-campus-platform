"""Add an immutable SemVer ECR tag to the image built from this git commit."""

import os
import subprocess

import boto3

REPOSITORY = "dv-mandey-michaelbrya-1364-app"


def main() -> None:
    tag = os.environ["RELEASE_TAG"]
    if not tag.startswith("v") or len(tag.split(".")) != 3:
        raise SystemExit("Release tag must be SemVer, e.g. v1.0.1")
    sha = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()  # noqa: S603, S607
    ecr = boto3.client("ecr", region_name="us-east-1")
    response = ecr.batch_get_image(repositoryName=REPOSITORY, imageIds=[{"imageTag": sha}])
    if not response["images"]:
        raise SystemExit(f"No SHA image in ECR for {sha}")
    manifest = response["images"][0]["imageManifest"]
    result = ecr.put_image(repositoryName=REPOSITORY, imageManifest=manifest, imageTag=tag)
    print(f"promoted={tag} digest={result['image']['imageId']['imageDigest']}")


if __name__ == "__main__":
    main()
