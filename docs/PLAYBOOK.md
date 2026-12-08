# Playbook – thuật toán và quy trình duyệt

Rút ra từ lần quét thực tế tháng 12/2026: 349 nghệ sĩ, 71 người có lịch, 484 sự kiện. Cách chạy xem ở [README](../README.md).

## 2. Nguyên tắc

1. **Mỗi nghệ sĩ tìm bằng 3 truy vấn**, gộp kết quả xong mới lọc:
   - `<link Facebook> lịch trình tháng M năm Y`
   - `<nghệ danh> lịch trình tháng M`
   - `<tên thật> lịch trình tháng M`

   Nếu chỉ tìm bằng link FB sẽ sót người. Muộii bị sót đúng vì lý do này: tìm bằng nghệ danh thì bài lịch đứng đầu.
2. **Chỉ quét nghệ sĩ có trong danh sách.** Bài của người trùng một phần tên thì loại, ví dụ "Vũ" và Châu Kha Vũ, "Khánh Linh" và Phùng Khánh Linh.
3. **Chỉ lấy đúng tháng và năm cần quét.** Poster của năm cũ hoặc tháng khác thì loại, kể cả khi tiêu đề có chữ "tháng 12".
4. **Gom từ nhiều poster.** Một nghệ sĩ có thể có vài bài: bản cập nhật, lịch 2 trang, bài của FC, bài báo. Phải gộp hết lại, ngày trùng thì giữ 1 dòng.
5. **Không tự đoán.** Nếu ảnh mờ, chú thích bị cắt hay ngày phải suy ra từ nguồn khác thì vẫn ghi nhưng phải chú thích rõ.

---

## 3. Các bước

```
artists.csv
   │
   ├─(1) Quét theo link FB     ─┐
   ├─(2) Quét theo nghệ danh    ├─► scan_fb/ scan_name/ scan_real/  (JSON + ảnh)
   ├─(3) Tra tên thật → (4) Quét theo tên thật ─┘
   │
   ▼
review.py ─► candidates.txt ─► (5) đọc poster bằng mắt ─► (6) ghi CSV + lưu poster
```

### 3.1 Tìm kiếm (`schedscan/crawl.py`)
- Mở Google Images với tham số `udm=2&hl=vi`, lấy tối đa **20 kết quả** (phần tử `[data-lpage]`).
- Bộ lọc tiêu đề, phải qua đủ 3 điều kiện:
  - có từ khoá `lịch`, `schedule` hoặc `calendar`;
  - **`month_ok`**: tiêu đề nhắc tới tháng đích (dạng `tháng 12`, `T12`, `12/2026`, `11-12/2026`, `December`, `Dec`); nếu tiêu đề có ghi năm thì năm đó phải là năm đích;
  - **`name_ok`**: tên nằm nguyên cụm trong tiêu đề.
    - Chữ đứng ngay trước tên phải là từ chức năng như `của`, `lịch`, `tháng`, `ca sĩ`…
    - Chữ đứng ngay sau tên không được viết hoa, vì viết hoa tức là đang thuộc tên người khác.
    - Hashtag viết liền cũng tính là khớp, ví dụ `#KhanhLinh` khớp nhưng `#PhungKhanhLinh` thì không.
    - Nếu link nằm trên trang FB của chính nghệ sĩ thì nhận luôn.
- Với mỗi nghệ sĩ, mở tối đa **6 bài**. Mỗi bài tải tối đa **8 ảnh** (ảnh rộng trên 300px, lấy bản phân giải cao nhất trong `srcset`).
- **`post_ok`**: đọc ngày đăng (aria-label của FB, hoặc `datetime` của Threads và Instagram). Chỉ giữ bài đăng trong tháng đích hoặc tháng liền trước, vì lịch tháng 12 thường được đăng từ cuối tháng 11. Bài không có ngày đăng vẫn giữ lại để đọc tay.
- Giữa 2 nghệ sĩ nghỉ ngẫu nhiên 12–20 giây (`SCS_SLEEP_MIN/MAX`). Bài đã mở được đánh dấu trong `work/seen/` và lần sau bỏ qua.

### 3.2 Tra tên thật (`schedscan/realname.py`)
- Truy vấn Google `ca sĩ <nghệ danh> tên thật`, đọc toàn bộ văn bản trên trang kết quả.
- Tìm các cụm `tên thật | tên khai sinh | tên đầy đủ | họ và tên | real name`. Trong khoảng 90 ký tự phía sau, lấy cụm từ 2–5 chữ viết hoa đầu tiên, với điều kiện:
  - **chữ đầu là một họ Việt** (Nguyễn, Trần, Lê…, có danh sách `SUR`);
  - không phải địa danh (danh sách `BADNAME`: Hà Nội, Hồ Chí Minh, Hàn Quốc…).
- Cụm nào xuất hiện nhiều nhất thì chọn. Số lần khớp từ 4 trở lên thì độ tin cậy là **Cao**, dưới 4 thì là **Thấp - cần kiểm tra**.
- Kết quả lưu vào `data/real_names.csv`. Lần sau **chỉ tra những người chưa có tên**, và tên đã sửa tay sẽ được giữ nguyên.
- Phải tự kiểm tra lại những dòng có độ tin cậy Thấp. Lỗi hay gặp:
  - lấy nhầm tên của người được nhắc cùng trang;
  - dính thêm chữ ở cuối tên, như "… Nghệ", "… Là".

### 3.3 Chạy song song
- Có 10 phiên trình duyệt (`default, s2…s10`), mỗi phiên dùng một profile riêng trong `work/profiles/`.
- Danh sách nghệ sĩ được chia đều cho 10 cửa sổ. Mỗi chế độ quét (fb, name, real) chạy xong mới sang chế độ sau.
- `caffeinate` giữ máy Mac không ngủ. Đêm 7/12, máy ngủ làm quá trình quét bị dừng khoảng 12 tiếng.
- Khi gặp captcha, cửa sổ đó ghi `CAPTCHA_WAIT` vào log, hiện thông báo, rồi cứ 15 giây kiểm tra lại. Bạn giải xong thì nó tự chạy tiếp từ đúng nghệ sĩ đang dở.
- Tham khảo thời gian của tháng 12/2026: 10 cửa sổ quét hết 349 nghệ sĩ trong khoảng 25–30 phút cho mỗi chế độ. Không gặp captcha nào.

---

## 4. Lọc tự động (`schedscan/extract.py → review`)

```bash
python3 -m schedscan review work/runs/2027-01/2027-01_* --month 1 --year 2027 --out candidates.txt
```
Chỉ giữ bài có ảnh và qua đủ `name_ok`, `month_ok`, `post_ok`. Mỗi bài liệt kê ngày đăng, tiêu đề, link, tên các file ảnh và 400 ký tự đầu của chú thích.

---

## 5. Đọc poster bằng mắt: checklist

Với mỗi nghệ sĩ trong `candidates.txt`:

| Kiểm tra | Loại khi |
|---|---|
| **Năm trên poster** | Poster ghi "DEC 24", "©2024", "Ngôi Sao Của Năm 2024", hoặc có sự kiện của năm cũ (ví dụ concert ATSH 2024) |
| **Đúng người** | Poster hoặc chú thích là của nghệ sĩ khác (ví dụ bài tìm theo Tez thực ra là poster của buitruonglinh, thì ghi cho buitruonglinh) |
| **Có phải lịch nghệ sĩ không** | Bài về lịch bắn pháo hoa, tử vi, du lịch tỉnh (gặp khi tìm "Pháo", "Tú Vi", "Thái Bình") |
| **Ảnh đầu không phải poster** | Ảnh đầu tiên của bài FB/IG có khi chỉ là ảnh sân khấu hoặc ảnh bìa bài báo. Khi đó đọc chú thích hoặc các ảnh còn lại |
| **Lịch nhiều trang** | Chú thích có "2 trang" hoặc "page 2", hay lịch dừng giữa tháng (Quốc Thiên dừng ở 17/12). Phải tìm thêm trang 2, thường có trên TikTok dạng photo hoặc bài của trang tin |
| **Ảnh mờ hoặc chú thích bị cắt** | Vẫn ghi, nhưng thêm "(ảnh mờ)" hoặc "(caption bị cắt)" vào cột Sự kiện |

So với dữ liệu đã có: nếu nghệ sĩ đã có lịch, chỉ bổ sung những ngày còn thiếu. Nếu lịch hiện có ít (dưới 5 sự kiện) hoặc dừng giữa tháng, nên tìm thêm poster cập nhật.

---

## 6. Đầu ra

| File | Nội dung |
|---|---|
| `lich_trinh_<YYYY-MM>.csv` | `Nghệ sĩ, Ngày (dd/mm/yyyy hoặc dd-dd/mm/yyyy), Sự kiện, Địa điểm, Nguồn (link bài gốc)` |
| `scan_log_<YYYY-MM>_final.csv` | `STT, Nghệ sĩ, Kết quả (Có/Không), Ghi chú, Số sự kiện` cho toàn bộ danh sách |
| `data/real_names.csv` | `Nghệ sĩ, Tên thật, Độ tin cậy, Số lần khớp, Các ứng viên, Nguồn`. Dùng lại cho mọi lần quét |
| `<slug>_<YYYY-MM>.jpg` | Poster gốc của từng nghệ sĩ |

Mẹo trình bày: ngày nhiều hôm thì ghi `05-06/12/2026`. Sự kiện chưa công bố thì ghi `TBU`, `TBA` hoặc `Đang cập nhật`, đúng như trên poster.

---

## 7. Bài học từ tháng 12/2026

| Vấn đề | Cách xử lý đã đưa vào quy trình |
|---|---|
| Chỉ tìm bằng link FB nên sót Muộii | Tìm bằng 3 truy vấn: link FB, nghệ danh, tên thật |
| Tìm "Vũ" ra Châu Kha Vũ, Khoi Vu, Vũ Trụ Say Hi | Bộ lọc `name_ok` khớp nguyên cụm và xét chữ đứng trước/sau tên |
| Mở bài tháng 11, bài năm 2025 | Bộ lọc `month_ok` trên tiêu đề và `post_ok` trên ngày đăng |
| Bài sai chiếm hết số bài được mở, bài đúng bị đẩy ra ngoài | Lọc trước khi mở bài; mở tối đa 6 bài (trước là 3) |
| Lịch 2 trang chỉ lấy được trang 1 | Tải tối đa 8 ảnh mỗi bài; checklist có mục lịch nhiều trang |
| Regex tên thật bắt cả chữ thường ("Bắt đầu phần được đánh") | Bỏ cờ `re.I`, bắt buộc chữ đầu là họ Việt, chặn địa danh |
| Máy ngủ qua đêm | `caffeinate` |
| Quét 1 cửa sổ mất 3–4 tiếng | 10 cửa sổ song song, khoảng 30 phút mỗi chế độ |
| Script nằm trong thư mục tạm, có thể bị xoá | Gom thành repo; dữ liệu chạy để trong `work/` |
| Quét lại từ đầu mỗi lần thì chậm và trùng | Bộ nhớ `seen/` chỉ mở bài mới; nghỉ 12–20 giây thay vì 25–40 giây; chờ tải trang 3,5 giây thay vì 5 giây |
| Đọc poster bằng mắt mất nhiều thời gian | OCR macOS tự trích ngày và sự kiện ra `auto_events.csv`; người chỉ cần duyệt bản nháp |

---

