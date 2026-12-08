"""Tra tên thật qua Google: "ca sĩ <nghệ danh> tên thật" -> chọn cụm tên xuất hiện nhiều nhất.

Điều kiện một ứng viên: 2–5 chữ viết hoa, chữ đầu là họ Việt, không phải địa danh.
Chỉ tra người chưa có tên trong real_names.csv (tên đã sửa tay được giữ nguyên).
"""
import collections
import csv
import os
import random
import re
import time
import urllib.parse

from . import config, data
from .browser import Browser

UP = "A-ZĐÀÁẢÃẠĂẰẮẲẴẶÂẦẤẨẪẬÈÉẺẼẸÊỀẾỂỄỆÌÍỈĨỊÒÓỎÕỌÔỒỐỔỖỘƠỜỚỞỠỢÙÚỦŨỤƯỪỨỬỮỰỲÝỶỸỴ"
LO = "a-zđàáảãạăằắẳẵặâầấẩẫậèéẻẽẹêềếểễệìíỉĩịòóỏõọôồốổỗộơờớởỡợùúủũụưừứửữựỳýỷỹỵ"
WORD = f"[{UP}][{LO}]+"
KEY = re.compile(r"(?i:tên thật|tên khai sinh|tên đầy đủ|họ và tên|real name|birth name)")
NAMES = re.compile(rf"{WORD}(?:\s+{WORD}){{1,4}}")
SURNAMES = set(
    "Nguyễn Trần Lê Phạm Hoàng Huỳnh Phan Vũ Võ Đặng Bùi Đỗ Hồ Ngô Dương Lý Đinh Trương Lâm Mai Tô Trịnh Đào Cao Hà "
    "Lương Châu Thái Tạ Đoàn Kiều Lưu Quách Từ Âu Diệp La Triệu Hứa Tăng Mạc Kim Văn Phùng Thân Khổng Ông Nghiêm Giang "
    "Chu Tống Lục Lại Hàn Quang Đàm Cù Tôn Viên Mã Doãn Bạch Khúc Bế Nông Lò Hầu Đồng Phí Tiêu Vương Lã Thạch Kha Ninh "
    "Lạc Quan Thiều Y H".split()
)
STOP = {"Facebook", "Instagram", "Tiktok", "Youtube", "Wikipedia", "Google", "Hình", "Ảnh", "Xem", "Tiểu", "Sinh",
        "Năm", "Ngày", "Ca", "Sĩ", "Nghệ", "Là"}
PLACES = {"Hà Nội", "Hồ Chí Minh", "Hàn Quốc", "Lâm Đồng", "Thái Bình", "Hải Phòng", "Đà Nẵng", "Cần Thơ",
          "Việt Nam", "Trung Quốc", "Hà Giang", "Hà Tĩnh", "Hà Nam"}


def extract_candidates(text):
    c = collections.Counter()
    for m in KEY.finditer(text):
        win = text[m.end():m.end() + 90].split("\n")[0]
        for g in NAMES.finditer(win):
            ws = g.group(0).split()
            while ws and ws[-1] in STOP:
                ws.pop()
            full = " ".join(ws)
            if len(ws) >= 2 and ws[0] in SURNAMES and full not in PLACES:
                c[full] += 1
                break
    return c


def lookup(start, end, part_path, session="default", profile=None):
    rows = data.load_artists()[start:end]
    have = data.real_name_map()
    br = Browser(session, profile)
    mine = []
    for k, r in enumerate(rows):
        n = r["Nghệ sĩ"]
        if n in have:
            continue
        url = "https://www.google.com/search?" + urllib.parse.urlencode({"q": f"ca sĩ {n} tên thật", "hl": "vi"})
        br.open_checked(url, n)
        txt = br.eval("JSON.stringify(document.body.innerText)") or ""
        c = extract_candidates(txt if isinstance(txt, str) else "")
        best, cnt = c.most_common(1)[0] if c else ("", 0)
        mine.append({"Nghệ sĩ": n, "Tên thật": best, "Số lần khớp": cnt,
                     "Độ tin cậy": ("Cao" if cnt >= 4 else "Thấp - cần kiểm tra") if best else "Không tìm được",
                     "Các ứng viên": "; ".join(f"{a}({b})" for a, b in c.most_common(4)), "Nguồn": "Google: " + url})
        print(f"#{start + k + 1} {n} -> {best} ({cnt})", flush=True)
        w = csv.DictWriter(open(part_path, "w", encoding="utf-8-sig", newline=""), fieldnames=data.REALNAME_FIELDS)
        w.writeheader()
        w.writerows(mine)
        time.sleep(random.uniform(config.SLEEP_MIN, config.SLEEP_MAX))
    print("WORKER_DONE", flush=True)


def merge(part_glob_dir):
    """Gộp các file part_*.csv vào real_names.csv; không ghi đè tên đã có."""
    import glob
    order = [r["Nghệ sĩ"] for r in data.load_artists()]
    d = data.load_realnames()
    for f in glob.glob(os.path.join(part_glob_dir, "realname_part_*.csv")):
        for r in csv.DictReader(open(f, encoding="utf-8-sig")):
            if not d.get(r["Nghệ sĩ"], {}).get("Tên thật"):
                d[r["Nghệ sĩ"]] = r
    data.save_realnames(d, order)
    n = sum(1 for x in order if d.get(x, {}).get("Tên thật"))
    print(f"real_names: {n}/{len(order)} có tên")
