#!/usr/bin/env bash
set -euo pipefail

usage() {
  echo "Usage: $0 BACKUP_FILE"
}

if [[ $# -ne 1 ]]; then
  usage >&2
  exit 2
fi

backup="$1"
if [[ ! -s "$backup" ]]; then
  echo "Backup file is missing or empty: $backup" >&2
  exit 1
fi
: "${PGHOST:=postgres}"
: "${PGPORT:=5432}"
: "${PGDATABASE:=campus}"
: "${PGUSER:=app_rw}"
: "${PGPASSWORD:?PGPASSWORD must be set}"
pg_restore --clean --if-exists --no-owner \
  --host "$PGHOST" --port "$PGPORT" --username "$PGUSER" \
  --dbname "$PGDATABASE" "$backup"
echo "Restore completed from $backup"
