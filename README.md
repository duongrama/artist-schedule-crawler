# schedscan – Quét lịch trình nghệ sĩ theo tháng

Công cụ này tự tìm poster lịch diễn hằng tháng của nghệ sĩ Việt trên Google Images, rồi lọc đúng người, đúng tháng và đúng năm. Nó tải poster và chú thích bài đăng về, đọc chữ trên poster (OCR) và tự trích ra bảng sự kiện theo từng ngày.

*Crawls monthly schedule posters of Vietnamese artists from Google Images, filters by artist/month/post date, OCRs posters and drafts a per-day event table. Python stdlib only + [agent-browser](https://www.npmjs.com/package/agent-browser).*

- Chỉ dùng thư viện chuẩn của Python 3.9 trở lên, không cần `pip install`.
- Chạy được trên macOS, Linux và Windows.
- Chạy song song nhiều cửa sổ trình duyệt. Khi Google bắt captcha, chương trình tạm dừng chờ bạn giải tay rồi tự chạy tiếp.
- Chế độ **hằng ngày** chỉ xử lý bài mới.

---

## Cài đặt

```bash
git clone <repo-url> && cd artist-schedule-crawler

# 1. Trình duyệt tự động
npm install -g agent-browser
agent-browser install            # tải Chromium (nếu không dùng Google Chrome sẵn có)

# 2. Danh sách nghệ sĩ của bạn
cp data/artists.example.csv data/artists.csv     # rồi sửa file này

# 3. (tuỳ chọn) cấu hình
cp .env.example .env

# 4. Kiểm tra môi trường
python3 -m schedscan doctor
```

OCR (không bắt buộc; nếu không có OCR thì chỉ trích được từ chú thích bài đăng):

| Hệ điều hành | Cách có OCR |
|---|---|
| macOS | Có sẵn (Vision framework), không cần cài gì |
| Linux | `sudo apt install tesseract-ocr tesseract-ocr-vie` |
| Windows | Cài [Tesseract](https://github.com/UB-Mannheim/tesseract/wiki) kèm gói ngôn ngữ `vie`, và thêm vào PATH |

## Dữ liệu đầu vào

`data/artists.csv` (UTF-8):

| Cột | Bắt buộc | Ví dụ |
|---|---|---|
| `Nghệ sĩ` | có | `Muộii` |
| `Facebook` | không | `https://www.facebook.com/thanhthao.muoii` |
| `slug` | không (tự tạo) | `muoii` |

`data/real_names.csv` được tạo tự động khi tra tên thật, và có thể sửa tay. Tên đã có trong file sẽ không bị tra lại.

## Sử dụng

```bash
# Quét trọn 1 tháng: link FB -> nghệ danh -> tra tên thật -> tên thật
python3 -m schedscan run --month 1 --year 2027 --workers 10

# Chỉ quét theo nghệ danh, 4 cửa sổ
python3 -m schedscan run --month 1 --year 2027 --workers 4 --modes name

# Quét bài mới hôm nay (dùng cho lịch chạy tự động)
python3 -m schedscan daily

# Cài chạy tự động mỗi ngày lúc 08:00 (macOS: launchd, Linux: in dòng crontab, Windows: in lệnh schtasks)
python3 -m schedscan schedule --time 08:00

# Lọc lại / trích lại từ dữ liệu đã quét
python3 -m schedscan review  work/runs/2027-01/2027-01_* --month 1 --year 2027 --out candidates.txt
python3 -m schedscan extract work/runs/2027-01/2027-01_* --month 1 --year 2027 --out out/

# Test
python3 -m unittest discover -s tests
```

### Kết quả

Kết quả nằm trong `work/runs/<YYYY-MM>/` (quét trọn tháng) hoặc `work/daily/<YYYY-MM-DD>/` (quét hằng ngày):

| File | Nội dung |
|---|---|
| `candidates_<YYYY-MM>.txt` | Các bài đã qua bộ lọc: tiêu đề, link, ngày đăng, ảnh, chú thích |
| `auto_events_<YYYY-MM>.csv` | **Bản nháp** sự kiện: Nghệ sĩ, Ngày, Nội dung, Cảnh báo (năm khác), Nguồn, Ảnh |
| `ocr_<slug>.txt` | Toàn bộ chữ đọc được từ poster và chú thích |
| `<YYYY-MM>_<mode>/` | JSON thô và ảnh đã tải |
| `*.log` | Nhật ký của từng cửa sổ (xem dòng `CAPTCHA_WAIT`) |

> ⚠️ `auto_events` chỉ là **bản nháp**, phải đối chiếu với poster trước khi dùng. OCR thường không đọc được chữ năm rất nhỏ (ví dụ "©2024"), nên poster năm cũ có thể lọt qua. Ảnh mờ cũng dễ ra chữ sai. Checklist duyệt nằm ở [docs/PLAYBOOK.md](docs/PLAYBOOK.md).

## Cách hoạt động

```
artists.csv ─┬─ fb   : "<link FB> lịch trình tháng M năm Y"  ─┐
             ├─ name : "<nghệ danh> lịch trình tháng M"       ├─► Google Images (udm=2)
             └─ real : "<tên thật> lịch trình tháng M"       ─┘        │
                                                                     ▼
        lọc tiêu đề: có từ "lịch/schedule" + đúng tháng/năm + đúng người (name_ok)
                                                                     ▼
        mở bài chưa xem (cache work/seen/) → ngày đăng thuộc tháng M hoặc M-1 (post_ok)
                                                                     ▼
        tải ảnh + chú thích → OCR → trích "dd.MM / dd-dd/MM" → auto_events.csv
```

Chi tiết thuật toán, checklist duyệt poster và các bài học rút ra nằm ở [docs/PLAYBOOK.md](docs/PLAYBOOK.md).

## Cấu trúc

```
schedscan/
  __main__.py     CLI
  config.py       cấu hình (env / .env), tự dò Chrome
  textutil.py     chuẩn hoá tiếng Việt, name_ok / MonthFilter (month_ok, post_ok, date_re)
  browser.py      bọc agent-browser, xử lý captcha
  crawl.py        tìm Google Images + mở bài + tải ảnh
  realname.py     tra tên thật, gộp kết quả
  extract.py      review + OCR + trích sự kiện
  orchestrate.py  chạy song song, run / daily
  notify.py       thông báo desktop
  ocr_macos.js    OCR bằng Vision (macOS)
tests/            unittest cho các bộ lọc
data/             artists.csv, real_names.csv (gitignored, có file *.example.csv)
work/             profile trình duyệt, cache, kết quả (gitignored)
```

## Lưu ý

- Tôn trọng điều khoản sử dụng của Google, Facebook, Instagram, Threads và TikTok. Giữ thời gian nghỉ mặc định (12–20 giây), đừng giảm quá thấp.
- Thư mục `work/profiles/` chứa cookie của trình duyệt. **Không chia sẻ hay commit thư mục này.**
- Máy phải đang thức trong lúc quét. Trên macOS chương trình tự giữ máy thức bằng `caffeinate`; trên Linux và Windows hãy tắt chế độ ngủ.
