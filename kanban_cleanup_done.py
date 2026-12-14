#!/usr/bin/env python3
"""Dọn card Kanban status done cũ hơn KEEP_HOURS giờ, trên mọi board.

Chạy bằng `hermes cron --no-agent`. Hermes bỏ shebang và chạy file .py bằng
Python của chính Hermes. stdout khác rỗng thì gửi nguyên văn; stdout rỗng thì
im. Exit khác 0 thì Hermes gửi báo lỗi.

Board nằm ở Hermes root dùng chung (`~/.hermes/kanban.db` và
`~/.hermes/kanban/boards/<slug>/`), không phải home của profile. Cron của
profile nào gọi script này cũng dọn cùng một board.
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time
from datetime import datetime

KEEP_HOURS = 24
HARD_DELETE = True  # False = chỉ archive, còn khôi phục được
BATCH = 40

HERMES = shutil.which("hermes") or os.path.expanduser("~/.local/bin/hermes")


def hermes(*args):
    return subprocess.run([HERMES, *args], capture_output=True, text=True)


def hermes_json(*args):
    proc = hermes(*args, "--json")
    if proc.returncode != 0:
        raise RuntimeError(f"hermes {' '.join(args)}: {proc.stderr.strip()}")
    try:
        return json.loads(proc.stdout)
    except json.JSONDecodeError as exc:
        raise RuntimeError(f"hermes {' '.join(args)}: stdout không phải JSON") from exc


def completed_epoch(value):
    """Epoch giây. Hermes nhận int, chuỗi số, hoặc ISO-8601; giá trị hỏng thì None."""
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return int(value)
    text = str(value).strip()
    if not text:
        return None
    try:
        return int(text)
    except ValueError:
        pass
    try:
        return int(datetime.fromisoformat(text.replace("Z", "+00:00")).timestamp())
    except ValueError:
        return None


def chunks(items, size):
    for start in range(0, len(items), size):
        yield items[start:start + size]


def archived_ids(proc):
    prefix = "Archived "
    return [
        line[len(prefix):].strip()
        for line in proc.stdout.splitlines()
        if line.startswith(prefix)
    ]


def apply_batch(board, ids, hard_delete):
    """Archive trước. `--rm` chỉ xoá card đã archive, và không gộp được vào cùng một lệnh."""
    errors = []
    archived = []
    for batch in chunks(ids, BATCH):
        proc = hermes("kanban", "--board", board, "archive", *batch)
        archived.extend(archived_ids(proc))
        if proc.returncode != 0:
            errors.append(proc.stderr.strip())
    if not hard_delete:
        return errors
    for batch in chunks(archived, BATCH):
        proc = hermes("kanban", "--board", board, "archive", "--rm", *batch)
        if proc.returncode != 0:
            errors.append(proc.stderr.strip())
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep-hours", type=float, default=KEEP_HOURS)
    parser.add_argument("--archive-only", action="store_true", default=not HARD_DELETE)
    parser.add_argument("--dry-run", action="store_true", help="chỉ liệt kê, không xoá")
    args = parser.parse_args()

    cutoff = time.time() - args.keep_hours * 3600
    if args.dry_run:
        action = "Sẽ dọn"
    elif args.archive_only:
        action = "Đã archive"
    else:
        action = "Đã xoá"
    failed = False
    boards = hermes_json("kanban", "boards", "list")
    if not isinstance(boards, list):
        raise RuntimeError("hermes kanban boards list --json không trả về một mảng")

    for board in (b.get("slug") for b in boards if isinstance(b, dict)):
        if not board:
            continue
        tasks = hermes_json("kanban", "--board", board, "list", "--status", "done")
        if not isinstance(tasks, list):
            raise RuntimeError(f"[{board}] hermes kanban list --json không trả về một mảng")
        expired = []
        unreadable = []
        for task in tasks:
            if not isinstance(task, dict):
                continue
            stamp = completed_epoch(task.get("completed_at"))
            if stamp is None:
                if task.get("completed_at") not in (None, ""):
                    unreadable.append(task)
                continue
            if stamp < cutoff:
                expired.append(task)
        if unreadable:
            print(f"[{board}] Giữ {len(unreadable)} card done vì completed_at không đọc được:")
            for task in unreadable:
                print(f"  - {task.get('id')}  {task.get('title')}")
        if not expired:
            continue
        errors = []
        if not args.dry_run:
            errors = apply_batch(board, [t["id"] for t in expired], not args.archive_only)
        print(f"[{board}] {action} {len(expired)} card done quá {args.keep_hours:g}h:")
        for task in expired:
            print(f"  - {task.get('id')}  {task.get('title')}")
        for err in errors:
            if not err:
                continue
            failed = True
            print(f"[{board}] LỖI: {err}")
    return 1 if failed else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except RuntimeError as exc:
        print(f"LỖI: {exc}", file=sys.stderr)
        sys.exit(1)
