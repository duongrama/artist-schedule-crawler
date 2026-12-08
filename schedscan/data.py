"""Đọc/ghi danh sách nghệ sĩ và tên thật."""
import csv
import os
import re

from . import config

REALNAME_FIELDS = ["Nghệ sĩ", "Tên thật", "Độ tin cậy", "Số lần khớp", "Các ứng viên", "Nguồn"]


def slugify(name):
    from .textutil import norm
    return re.sub(r"\s+", "-", norm(name).strip()) or "artist"


def load_artists(path=None):
    """artists.csv: cột bắt buộc `Nghệ sĩ`; tuỳ chọn `Facebook`, `slug`."""
    rows = list(csv.DictReader(open(path or config.ARTISTS_CSV, encoding="utf-8-sig")))
    for r in rows:
        r["Nghệ sĩ"] = r["Nghệ sĩ"].strip()
        r["Facebook"] = (r.get("Facebook") or "").strip()
        r["slug"] = (r.get("slug") or "").strip() or slugify(r["Nghệ sĩ"])
    return rows


def load_realnames(path=None):
    p = path or config.REALNAMES_CSV
    if not os.path.exists(p):
        return {}
    return {r["Nghệ sĩ"]: r for r in csv.DictReader(open(p, encoding="utf-8-sig"))}


def real_name_map(path=None):
    return {k: v["Tên thật"] for k, v in load_realnames(path).items() if v.get("Tên thật")}


def save_realnames(d, order, path=None):
    p = path or config.REALNAMES_CSV
    w = csv.DictWriter(open(p, "w", encoding="utf-8-sig", newline=""), fieldnames=REALNAME_FIELDS, extrasaction="ignore")
    w.writeheader()
    w.writerows([d[n] for n in order if n in d])
