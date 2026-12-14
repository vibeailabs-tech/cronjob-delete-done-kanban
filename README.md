# cron-delete-done-kanban

Cron job cho [Hermes Agent](https://hermesagent.com/docs): mỗi ngày lúc 00:00 xoá card
Kanban `done` cũ hơn 24 giờ.

Chạy ở chế độ `--no-agent`: script thuần, không gọi LLM, không tốn token. Hermes bỏ
shebang và chạy file `.py` bằng Python của Hermes. Script chỉ dùng thư viện chuẩn.

## Cách hoạt động

1. `hermes kanban boards list --json` — mọi board đang dùng, không gồm board đã archive.
2. Với từng board: `hermes kanban --board <slug> list --status done --json`.
3. Card có `completed_at` cũ hơn 24 giờ thì bị dọn. Hermes ghi mốc này bằng epoch giây,
   chuỗi số, hoặc ISO-8601. Card thiếu mốc, hoặc mốc không đọc được, được giữ lại.
4. `hermes kanban archive <ids>`, rồi `hermes kanban archive --rm <ids>`. Hai bước không
   gộp được một lệnh: `--rm` chỉ xoá card đã ở trạng thái `archived`.
5. In card đã dọn. Không có gì để dọn và không có mốc hỏng thì không in gì, cron im lặng.

`kanban list` của Hermes còn tính lại card `ready` trước khi trả danh sách. Job này
kéo theo bước đó.

Chỉ card `done` bị đưa vào archive. Card `todo`, `ready`, `running`, `review`,
`blocked`, `scheduled` không bị chọn. Card đã archive từ trước không nằm trong danh
sách `done`, nên không bị đụng.

Lúc archive, Hermes gỡ workspace kiểu `scratch` (workspace `dir` được giữ). Lúc
`--rm`, Hermes xoá hàng task cùng comment, event, run, subscription thông báo, và
liên kết cha/con. File attachment trên đĩa không nằm trong bước `--rm`.

## Board và profile

Board dùng chung một Hermes root: `default` ở `~/.hermes/kanban.db`, board khác ở
`~/.hermes/kanban/boards/<slug>/`. Profile không có board riêng. Cron của profile nào
gọi script này cũng dọn cùng board đó.

Job thì thuộc profile. Gateway multiplex tick cron của từng profile đang phục vụ, và
script phải nằm trong `scripts/` của chính profile đó. `install.sh` đọc
`active_profile` khi không chỉ định `PROFILE`.

## Cài đặt

Yêu cầu: Hermes Agent đã cài, gateway của profile đó đang chạy (`hermes cron status`).

```bash
git clone <repo-url> && cd cron-delete-done-kanban
./install.sh
```

Chạy lại `./install.sh` thì sửa job cùng tên, không tạo job thứ hai.

```bash
TIMEZONE=Asia/Ho_Chi_Minh DELIVER=telegram PROFILE=default ./install.sh
```

| Biến | Mặc định | Ý nghĩa |
|---|---|---|
| `TIMEZONE` | `Asia/Ho_Chi_Minh` | Múi giờ của mốc 00:00 |
| `DELIVER` | `local` | Nơi nhận báo cáo (`local`, `telegram`, `discord`, ...) |
| `PROFILE` | profile đang active, không có thì `default` | Profile sở hữu job |
| `HERMES_HOME` | `~/.hermes` | Hermes root. Nếu trỏ vào `profiles/<tên>` thì đó là profile được cài |

Job được ghim `--catch-up on` và `--no-wrap-response`. Máy tắt qua 00:00 thì lần
gateway chạy lại sẽ dọn một lần, kể cả khi `cron.catch_up_missed` đang tắt. Báo cáo
là đúng stdout của script, không bọc thêm đầu cuối của cron.

## Chạy thử trước khi bật

```bash
python3 kanban_cleanup_done.py --dry-run          # chỉ liệt kê, không xoá
python3 kanban_cleanup_done.py --archive-only     # archive, không xoá hẳn
python3 kanban_cleanup_done.py --keep-hours 48    # giữ card done trong 48h
```

`--dry-run` vẫn gọi `kanban list`, nên Hermes vẫn tính lại card `ready`. Nó không archive.

## Cấu hình

Cron không truyền tham số cho script. Sửa hằng số ở đầu `kanban_cleanup_done.py`,
rồi chạy lại `./install.sh` để chép file vào `scripts/`:

| Hằng số | Mặc định | Ý nghĩa |
|---|---|---|
| `KEEP_HOURS` | `24` | Giữ card done trong N giờ gần nhất |
| `HARD_DELETE` | `True` | `False` = chỉ archive, vẫn khôi phục được |

## Lưu ý

- **`HARD_DELETE = True` thì không khôi phục được.** Comment, event, run, subscription
  và liên kết cha/con đi cùng card.
- **Card con mất liên kết tới card cha đã xoá.** Card con không bị xoá. Archive cha
  còn khiến Hermes xét lại card con đang bị chặn bởi cha đó.
- **Máy tắt lúc 00:00.** Với `--catch-up on`, job chạy một lần khi gateway trở lại.
  Mốc 24 giờ tính theo lúc chạy thực tế. Lần bỏ qua ghi trong `hermes cron runs`.
- **Exit khác 0** thì Hermes gửi báo lỗi, dù stdout có rỗng. Script hỏng không im lặng.
- **`hermes cron doctor`** soi script mất, job quá hạn, và lần chạy lỗi.

## Gỡ

```bash
hermes cron remove kanban-cleanup-done
rm ~/.hermes/scripts/kanban_cleanup_done.py
```

Profile khác `default` thì thêm `-p <tên>` và xoá script trong
`~/.hermes/profiles/<tên>/scripts/`.
