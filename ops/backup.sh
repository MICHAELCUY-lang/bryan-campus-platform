#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: $0 OUTPUT_FILE"
}

if [[ $# -ne 1 ]]; then
  usage >&2
  exit 2
fi

output="$1"
mkdir -p "$(dirname "$output")"
: "${PGHOST:=postgres}"
: "${PGPORT:=5432}"
: "${PGDATABASE:=campus}"
: "${PGUSER:=app_rw}"
: "${PGPASSWORD:?PGPASSWORD must be set}"
pg_dump --format=custom --no-owner --file "$output" \
  --host "$PGHOST" --port "$PGPORT" --username "$PGUSER" "$PGDATABASE"
test -s "$output"
echo "Backup written to $output"
