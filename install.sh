#!/usr/bin/env bash
# Chép script vào scripts/ của profile và đăng ký cron --no-agent lúc 00:00.
# Chạy lại thì sửa job cùng tên, không tạo job thứ hai.
set -euo pipefail

JOB_NAME="kanban-cleanup-done"
SCRIPT="kanban_cleanup_done.py"
TIMEZONE="${TIMEZONE:-Asia/Ho_Chi_Minh}"
DELIVER="${DELIVER:-local}"
ROOT="${HERMES_HOME:-$HOME/.hermes}"

# HERMES_HOME trỏ thẳng vào một profile thì root là thư mục cha của profiles/.
if [[ "$(basename "$(dirname "$ROOT")")" == "profiles" ]]; then
  PROFILE="${PROFILE:-$(basename "$ROOT")}"
  ROOT="$(dirname "$(dirname "$ROOT")")"
fi

if [[ -z "${PROFILE:-}" && -f "$ROOT/active_profile" ]]; then
  PROFILE="$(tr -d '[:space:]' < "$ROOT/active_profile")"
fi
PROFILE="${PROFILE:-default}"

if [[ "$PROFILE" == "default" ]]; then
  AGENT_HOME="$ROOT"
  HERMES=(hermes)
else
  AGENT_HOME="$ROOT/profiles/$PROFILE"
  HERMES=(hermes -p "$PROFILE")
fi

if [[ ! -d "$AGENT_HOME" ]]; then
  echo "Không thấy home của profile '$PROFILE' tại $AGENT_HOME" >&2
  exit 1
fi

mkdir -p "$AGENT_HOME/scripts"
cp "$(dirname "$0")/$SCRIPT" "$AGENT_HOME/scripts/$SCRIPT"

JOBS_FILE="$AGENT_HOME/cron/jobs.json"
JOB_IDS=()
while IFS= read -r job_id; do
  [[ -n "$job_id" ]] && JOB_IDS+=("$job_id")
done < <(python3 - "$JOBS_FILE" "$JOB_NAME" <<'PY'
import json
import sys
from pathlib import Path

path, name = Path(sys.argv[1]), sys.argv[2]
if not path.is_file():
    raise SystemExit(0)
data = json.loads(path.read_text())
jobs = data.get("jobs", []) if isinstance(data, dict) else data
for job in jobs:
    if isinstance(job, dict) and job.get("name") == name and job.get("id"):
        print(job["id"])
PY
)

CRON_ARGS=(
  --script "$SCRIPT"
  --no-agent
  --timezone "$TIMEZONE"
  --deliver "$DELIVER"
  --catch-up on
  --no-wrap-response
)

if [[ ${#JOB_IDS[@]} -eq 0 ]]; then
  "${HERMES[@]}" cron create "0 0 * * *" --name "$JOB_NAME" "${CRON_ARGS[@]}"
  echo "Đã đăng ký '$JOB_NAME' trên profile $PROFILE."
else
  for job_id in "${JOB_IDS[@]}"; do
    "${HERMES[@]}" cron edit "$job_id" --schedule "0 0 * * *" "${CRON_ARGS[@]}"
    echo "Đã cập nhật '$JOB_NAME' ($job_id) trên profile $PROFILE."
  done
fi

echo "Script: $AGENT_HOME/scripts/$SCRIPT"
echo "Kiểm tra: ${HERMES[*]} cron list"
