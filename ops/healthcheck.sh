#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: $0 URL"
}

if [[ $# -ne 1 ]]; then
  usage >&2
  exit 2
fi

url="$1"
response="$(curl --fail --silent --show-error --max-time 10 "$url")"
if ! grep -q '"status":"ok"' <<<"$response"; then
  echo "Health check failed: $response" >&2
  exit 1
fi
echo "$response"
