# cronjob-delete-done-kanban

Cron job cho [Hermes Agent](https://hermes-agent.nousresearch.com): mỗi ngày lúc 00:00 xoá các card
Kanban đã `done`, chỉ giữ lại card done trong 24 giờ gần nhất.

Chạy ở chế độ `--no-agent` (script thuần, không gọi LLM, không tốn token).

## Cách hoạt động

1. Lấy danh sách board: `hermes kanban boards list --json`.
2. Với từng board: `hermes kanban --board <slug> list --status done --json`.
3. Chọn card có `completed_at` cũ hơn 24 giờ (card thiếu `completed_at` được giữ lại).
4. `hermes kanban archive <ids>`, rồi `hermes kanban archive --rm <ids>` để xoá vĩnh viễn
   (Hermes chỉ cho xoá hẳn card đã archive).
5. In danh sách card đã xoá. Không có gì để xoá thì không in gì, cron im lặng.

Chỉ card `done` bị đụng tới. Card `todo`, `ready`, `running`, `review`, `blocked`, `scheduled`
và card đã archive từ trước không bị ảnh hưởng.

## Cài đặt

Yêu cầu: Hermes Agent đã cài, gateway đang chạy (`hermes cron status`).

```bash
git clone <repo-url> && cd cronjob-delete-done-kanban
./install.sh
```

`install.sh` chép script vào `~/.hermes/scripts/` và đăng ký job `kanban-cleanup-done`
với lịch `0 0 * * *`. Tuỳ chỉnh qua biến môi trường:

```bash
TIMEZONE=Asia/Ho_Chi_Minh DELIVER=telegram ./install.sh
```

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `TIMEZONE` | `Asia/Ho_Chi_Minh` | Múi giờ của mốc 00:00 |
| `DELIVER` | `local` | Nơi nhận báo cáo (`local`, `telegram`, `discord`, ...) |

## Chạy thử trước khi bật

```bash
python3 kanban_cleanup_done.py --dry-run          # chỉ liệt kê, không xoá
python3 kanban_cleanup_done.py --archive-only     # archive, không xoá hẳn
python3 kanban_cleanup_done.py --keep-hours 48    # giữ card done trong 48h
```

## Cấu hình

Cron của Hermes không truyền tham số cho script, nên giá trị mặc định nằm ở đầu
`kanban_cleanup_done.py` (sửa xong chạy lại `./install.sh` hoặc chép lại file):

| Hằng số | Mặc định | Ý nghĩa |
|---|---|---|
| `KEEP_HOURS` | `24` | Giữ card done trong N giờ gần nhất |
| `HARD_DELETE` | `True` | `False` = chỉ archive, vẫn khôi phục được |

## Lưu ý

- **Không khôi phục được.** Với `HARD_DELETE = True`, card bị xoá cùng comment, event,
  attachment và liên kết cha/con.
- **Card con mất liên kết tới card cha đã xoá.** Card con vẫn chạy bình thường, chỉ mất tham chiếu.
- **Máy tắt lúc 00:00.** Nếu `cron.catch_up_missed: true`, job chạy bù khi máy bật lại; mốc 24 giờ
  tính theo lúc chạy thực tế.
- **Nhiều profile.** Job thuộc profile chạy `install.sh`; Kanban dùng chung giữa các profile nên
  chỉ cần cài một lần.

## Gỡ

```bash
hermes cron remove kanban-cleanup-done
rm ~/.hermes/scripts/kanban_cleanup_done.py
```
