#!/usr/bin/env bash
# Cài script vào Hermes và đăng ký cron job chạy 00:00 hằng ngày.
set -euo pipefail

HERMES_HOME="${HERMES_HOME:-$HOME/.hermes}"
JOB_NAME="kanban-cleanup-done"
SCRIPT="kanban_cleanup_done.py"
TIMEZONE="${TIMEZONE:-Asia/Ho_Chi_Minh}"
DELIVER="${DELIVER:-local}"

mkdir -p "$HERMES_HOME/scripts"
cp "$(dirname "$0")/$SCRIPT" "$HERMES_HOME/scripts/$SCRIPT"

hermes cron create "0 0 * * *" \
  --name "$JOB_NAME" \
  --script "$SCRIPT" \
  --no-agent \
  --timezone "$TIMEZONE" \
  --deliver "$DELIVER"

echo "Đã đăng ký job '$JOB_NAME'. Kiểm tra: hermes cron list"
