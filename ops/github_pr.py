"""Create the project issue and draft PR using the existing Git credential helper."""

import shutil
import subprocess

import httpx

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
    token = fields.get("password")
    if not token:
        raise SystemExit("Git credential helper has no GitHub token")
    client = httpx.Client(
        base_url="https://api.github.com",
        headers={"Authorization": f"Bearer {token}", "Accept": "application/vnd.github+json"},
        timeout=20,
    )
    issues = client.get(f"/repos/{REPO}/issues", params={"state": "open", "per_page": 100})
    issues.raise_for_status()
    issue = next((i for i in issues.json() if i["title"] == "Implement personal Podcast episodes variant"), None)
    if issue is None:
        response = client.post(
            f"/repos/{REPO}/issues",
            json={
                "title": "Implement personal Podcast episodes variant",
                "body": (
                    "Track MySQL, two-node k3s, S3 backup/restore, secrets, monitoring, logging and report evidence."
                ),
            },
        )
        response.raise_for_status()
        issue = response.json()
    print(f"issue={issue['html_url']}")
    pulls = client.get(
        f"/repos/{REPO}/pulls",
        params={"head": "MICHAELCUY-lang:codex/personal-variant", "state": "open"},
    )
    pulls.raise_for_status()
    pull = pulls.json()[0] if pulls.json() else None
    if pull is None:
        response = client.post(
            f"/repos/{REPO}/pulls",
            json={
                "title": "feat: apply personal Podcast episodes variant",
                "head": "codex/personal-variant",
                "base": "main",
                "draft": True,
                "body": (
                    f"Closes #{issue['number']}\n\nImplements the personal variant on AWS Learner Lab. "
                    "Live evidence and remaining work are tracked in REPORT.md. Video will be recorded by the student."
                ),
            },
        )
        response.raise_for_status()
        pull = response.json()
    print(f"pr={pull['html_url']}")


if __name__ == "__main__":
    main()
