"""Encrypt current Learner Lab credentials into GitHub Actions repository secrets."""

import base64
import shutil
import subprocess

import boto3
import httpx
from nacl.public import PublicKey, SealedBox

REPO = "MICHAELCUY-lang/bryan-campus-platform"


def main() -> None:
    git = shutil.which("git")
    if git is None:
        raise SystemExit("git executable not found")
    filled = subprocess.run(  # noqa: S603
        [git, "credential", "fill"],
        input="protocol=https\nhost=github.com\n\n",
        text=True,
        capture_output=True,
        check=True,
    )
    fields = dict(line.split("=", 1) for line in filled.stdout.splitlines() if "=" in line)
    token = fields["password"]
    client = httpx.Client(
        base_url="https://api.github.com",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
        timeout=20,
    )
    key_response = client.get(f"/repos/{REPO}/actions/secrets/public-key")
    key_response.raise_for_status()
    key_data = key_response.json()
    public_key = PublicKey(base64.b64decode(key_data["key"]))
    box = SealedBox(public_key)
    credentials = boto3.Session().get_credentials().get_frozen_credentials()
    values = {
        "AWS_ACCESS_KEY_ID": credentials.access_key,
        "AWS_SECRET_ACCESS_KEY": credentials.secret_key,
        "AWS_SESSION_TOKEN": credentials.token,
    }
    for name, value in values.items():
        if not value:
            raise SystemExit(f"{name} unavailable in current AWS profile")
        encrypted = base64.b64encode(box.encrypt(value.encode())).decode()
        response = client.put(
            f"/repos/{REPO}/actions/secrets/{name}",
            json={"encrypted_value": encrypted, "key_id": key_data["key_id"]},
        )
        response.raise_for_status()
        print(f"{name}: stored (HTTP {response.status_code})")


if __name__ == "__main__":
    main()
