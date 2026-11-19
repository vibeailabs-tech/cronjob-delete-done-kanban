#!/usr/bin/env python3
"""Dọn các card Kanban đã done quá KEEP_HOURS giờ trên mọi board của Hermes.

Chạy bằng `hermes cron` ở chế độ --no-agent: stdout được gửi nguyên văn,
stdout rỗng = im lặng. Chạy tay: python kanban_cleanup_done.py --dry-run
"""
import argparse
import json
import os
import shutil
import subprocess
import sys
import time

KEEP_HOURS = 24
HARD_DELETE = True  # False = chỉ archive (còn khôi phục/tra cứu được)

HERMES = shutil.which("hermes") or os.path.expanduser("~/.local/bin/hermes")


def hermes(*args):
    return subprocess.run([HERMES, *args], capture_output=True, text=True)


def hermes_json(*args):
    proc = hermes(*args, "--json")
    if proc.returncode != 0:
        raise RuntimeError(f"hermes {' '.join(args)}: {proc.stderr.strip()}")
    return json.loads(proc.stdout)


def expired_done_tasks(board, cutoff):
    tasks = hermes_json("kanban", "--board", board, "list", "--status", "done")
    # Card done thiếu completed_at thì giữ lại, không đoán.
    return [t for t in tasks if t.get("completed_at") and t["completed_at"] < cutoff]


def cleanup_board(board, cutoff, hard_delete, dry_run):
    tasks = expired_done_tasks(board, cutoff)
    if not tasks or dry_run:
        return tasks, []
    ids = [t["id"] for t in tasks]
    steps = [("archive", *ids)] + ([("archive", "--rm", *ids)] if hard_delete else [])
    errors = []
    for step in steps:
        proc = hermes("kanban", "--board", board, *step)
        if proc.returncode != 0:
            errors.append(proc.stderr.strip())
    return tasks, errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--keep-hours", type=float, default=KEEP_HOURS)
    parser.add_argument("--archive-only", action="store_true", default=not HARD_DELETE)
    parser.add_argument("--dry-run", action="store_true", help="chỉ liệt kê, không xoá")
    args = parser.parse_args()

    cutoff = time.time() - args.keep_hours * 3600
    action = "Sẽ dọn" if args.dry_run else ("Đã archive" if args.archive_only else "Đã xoá")
    failed = False
    for board in (b["slug"] for b in hermes_json("kanban", "boards", "list")):
        tasks, errors = cleanup_board(board, cutoff, not args.archive_only, args.dry_run)
        if tasks:
            print(f"[{board}] {action} {len(tasks)} card done quá {args.keep_hours:g}h:")
            for t in tasks:
                print(f"  - {t['id']}  {t['title']}")
        for err in errors:
            failed = True
            print(f"[{board}] LỖI: {err}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
