"""Mark project PR ready and merge it after both protected checks pass."""

import argparse
import shutil
import subprocess
import time

import httpx

REPO = "MICHAELCUY-lang/bryan-campus-platform"


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("pr", type=int)
    args = parser.parse_args()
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
    client = httpx.Client(
        base_url="https://api.github.com",
        headers={"Authorization": f"Bearer {fields['password']}", "Accept": "application/vnd.github+json"},
        timeout=20,
    )
    path = f"/repos/{REPO}/pulls/{args.pr}"
    response = client.get(path)
    response.raise_for_status()
    pull = response.json()
    if pull["draft"]:
        mutation = "mutation($id:ID!){markPullRequestReadyForReview(input:{pullRequestId:$id}){pullRequest{isDraft}}}"
        response = client.post("/graphql", json={"query": mutation, "variables": {"id": pull["node_id"]}})
        response.raise_for_status()
        if response.json().get("errors"):
            raise SystemExit(response.json()["errors"])
        print("PR marked ready", flush=True)

    sha = pull["head"]["sha"]
    for _ in range(36):
        response = client.get(f"/repos/{REPO}/commits/{sha}/check-runs")
        response.raise_for_status()
        checks = {item["name"]: item["conclusion"] for item in response.json()["check_runs"]}
        print(f"checks={checks}", flush=True)
        if checks.get("test") == "success" and checks.get("gates") == "success":
            break
        if any(checks.get(name) in {"failure", "cancelled", "timed_out"} for name in ("test", "gates")):
            raise SystemExit("Required check failed")
        time.sleep(10)
    else:
        raise SystemExit("Required checks did not finish")

    response = client.put(f"{path}/merge", json={"sha": sha, "merge_method": "squash"})
    if response.status_code != 200:
        raise SystemExit(f"Merge failed: HTTP {response.status_code} {response.text[:500]}")
    print(f"merged={response.json()['merged']} sha={response.json()['sha']}")


if __name__ == "__main__":
    main()
