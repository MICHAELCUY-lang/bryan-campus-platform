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
: "${MYSQL_HOST:=dv-mandey-michaelbrya-1364-mysql}"
: "${MYSQL_PORT:=3306}"
: "${MYSQL_DATABASE:=campus}"
: "${MYSQL_USER:=backup}"
: "${MYSQL_PWD:?MYSQL_PWD must be set}"
mysqldump --single-transaction --set-gtid-purged=OFF --no-tablespaces \
  --host="$MYSQL_HOST" --port="$MYSQL_PORT" --user="$MYSQL_USER" \
  "$MYSQL_DATABASE" > "$output"
test -s "$output"
echo "MySQL backup written to $output"
