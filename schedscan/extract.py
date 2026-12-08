"""Lọc ứng viên (review) và tự trích sự kiện từ poster bằng OCR (extract).

OCR backend (tự chọn):
  - macOS : Vision framework qua JXA (ocr_macos.js), không cần cài thêm
  - khác  : tesseract nếu có (`tesseract` + gói ngôn ngữ `vie`)
  - không có OCR: chỉ trích từ caption
"""
import csv
import glob
import json
import os
import platform
import re
import shutil
import subprocess

from . import data
from .textutil import MonthFilter, name_ok, norm, unacc

HERE = os.path.dirname(os.path.abspath(__file__))
FIELDS = ["Nghệ sĩ", "Ngày", "Nội dung (tự trích)", "Cảnh báo", "Nguồn", "Ảnh"]


def ocr_backend():
    if platform.system() == "Darwin":
        return "macos"
    if shutil.which("tesseract"):
        return "tesseract"
    return None


def ocr(files):
    """Trả về list (path, text)."""
    b = ocr_backend()
    if not files or not b:
        return [(f, "") for f in files]
    if b == "macos":
        raw = subprocess.run(["osascript", "-l", "JavaScript", os.path.join(HERE, "ocr_macos.js")] + files,
                             capture_output=True, text=True, timeout=600).stdout
        blocks = raw.split("### ")[1:]
        return [(b_.split("\n", 1)[0].strip(), b_.split("\n", 1)[1] if "\n" in b_ else "") for b_ in blocks]
    out = []
    for f in files:
        t = subprocess.run(["tesseract", f, "-", "-l", "vie+eng"], capture_output=True, text=True, timeout=120).stdout
        out.append((f, t))
    return out


def iter_candidates(dirs, month, year):
    """Các bài đã qua cả 3 bộ lọc (đúng người, đúng tháng, ngày đăng) và có ảnh."""
    mf = MonthFilter(month, year)
    real = data.real_name_map()
    seen = set()
    for d in dirs:
        for f in sorted(glob.glob(os.path.join(d, "*.json"))):
            j = json.load(open(f, encoding="utf-8"))
            n = j["artist"]
            for c in j["cands"]:
                if not c["files"] or c["lp"] in seen:
                    continue
                if not (name_ok(c["title"], n) or (n in real and name_ok(c["title"], real[n]))):
                    continue
                if not (mf.month_ok(c["title"] + " " + c["desc"][:200]) and mf.post_ok(c["ts"])):
                    continue
                seen.add(c["lp"])
                yield n, c


def review(dirs, month, year, out_path):
    lines, artists = [], set()
    for n, c in iter_candidates(dirs, month, year):
        if n not in artists:
            lines.append(f"## {n}")
            artists.add(n)
        ts = c["ts"][0].split("\n")[0] if c["ts"] else ""
        lines.append(f"  ts={ts} | {c['title'][:90]}\n    {c['lp']}\n    files={[os.path.basename(x) for x in c['files']]}\n"
                     f"    desc={c['desc'][:400]!r}")
    open(out_path, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print(f"review: {len(artists)} nghệ sĩ có bài -> {out_path}")
    return len(artists)


def extract(dirs, month, year, out_dir):
    mf = MonthFilter(month, year)
    real = data.real_name_map()
    rows = []
    ok_years = {str(year), str(year + 1)}
    for n, c in iter_candidates(dirs, month, year):
        keys = [norm(n).replace(" ", "")] + ([norm(real[n]).replace(" ", "")] if n in real else [])
        texts = []
        for _, t in ocr(c["files"]):
            # chỉ giữ ảnh là poster lịch của đúng người
            if any(k in norm(t).replace(" ", "") for k in keys) or re.search(
                    rf"schedule|lich|thang\s*0?{month}\b|{mf.en}", unacc(t)):
                texts.append(t)
        ocr_txt = "\n".join(texts)
        yrs = set(re.findall(r"(?<!\d)(20[12]\d)(?!\d)", ocr_txt))
        yrs |= {"20" + x for x in re.findall(r"\b(?:DEC|THÁNG\s*\d+)\s*['’]?(\d{2})\b", ocr_txt.upper())}
        bad = yrs - ok_years
        warn = "NĂM KHÁC: " + ",".join(sorted(bad)) if bad else ""
        text = c["desc"] + "\n" + ocr_txt
        open(os.path.join(out_dir, f"ocr_{data.slugify(n)}.txt"), "a", encoding="utf-8").write(f"### {c['lp']}\n{text}\n")
        lines = [l.strip() for l in text.split("\n") if l.strip()]
        for i, l in enumerate(lines):
            for m in mf.date_re.finditer(l):
                a, b = m.group(1), m.group(2)
                if not 1 <= int(a) <= 31:
                    continue
                day = f"{int(a):02d}" + (f"-{int(b):02d}" if b else "")
                nxt = lines[i + 1] if i + 1 < len(lines) else ""
                ctx = l[m.end():].strip(" :|-–•")[:80]
                if len(ctx) < 4 or re.fullmatch(r"[\d\s./\-–:)(✨]+", ctx):
                    ctx = nxt[:80]
                if re.fullmatch(r"[\d\s./\-–:)(✨]*", ctx):
                    continue
                rows.append({"Nghệ sĩ": n, "Ngày": f"{day}/{month:02d}/{year}", "Nội dung (tự trích)": ctx,
                             "Cảnh báo": warn, "Nguồn": c["lp"], "Ảnh": c["files"][0]})
    uniq = {}
    for r in rows:
        uniq.setdefault((r["Nghệ sĩ"], r["Ngày"], r["Nội dung (tự trích)"][:20]), r)
    rows = sorted(uniq.values(), key=lambda r: (r["Nghệ sĩ"], r["Ngày"]))
    p = os.path.join(out_dir, f"auto_events_{year}-{month:02d}.csv")
    w = csv.DictWriter(open(p, "w", encoding="utf-8-sig", newline=""), fieldnames=FIELDS)
    w.writeheader()
    w.writerows(rows)
    print(f"extract: {len(rows)} dòng, {len({r['Nghệ sĩ'] for r in rows})} nghệ sĩ (OCR={ocr_backend()}) -> {p}")
    return p
