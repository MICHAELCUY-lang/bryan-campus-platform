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
: "${MYSQL_HOST:=dv-mandey-michaelbrya-1364-mysql}"
: "${MYSQL_PORT:=3306}"
: "${MYSQL_DATABASE:=campus}"
: "${MYSQL_USER:=admin}"
: "${MYSQL_PWD:?MYSQL_PWD must be set}"
mysql --host="$MYSQL_HOST" --port="$MYSQL_PORT" --user="$MYSQL_USER" \
  "$MYSQL_DATABASE" < "$backup"
echo "MySQL restore completed from $backup"
