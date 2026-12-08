"""Bước quét: tìm Google Images theo 1 chế độ, lọc ứng viên, mở bài mới, tải ảnh + caption + ngày đăng.

Chế độ (mode):
  fb   : "<link Facebook> lịch trình tháng M năm Y"
  name : "<nghệ danh> lịch trình tháng M"
  real : "<tên thật> lịch trình tháng M"
"""
import hashlib
import json
import os
import random
import time
import urllib.parse
import urllib.request
import socket

from . import config, data
from .browser import Browser
from .textutil import MonthFilter, name_ok, norm, title_has_keyword

socket.setdefaulttimeout(20)

JS_RESULTS = (
    'JSON.stringify([...document.querySelectorAll("[data-lpage]")].slice(0,%d).map(e=>({lp:e.getAttribute("data-lpage"),'
    't:e.innerText.replace(/\\n/g," ").slice(0,160),img:(e.querySelector("img")||{}).src||""})))'
)
JS_POST = (
    'JSON.stringify({u:location.href,desc:(document.querySelector("meta[property=\\"og:description\\"]")||{}).content||"",'
    'ts:[...new Set([...document.querySelectorAll("a[aria-label], a[href*=\\"/posts/\\"], span, time")].map(e=>(e.getAttribute("aria-label")||'
    'e.getAttribute("datetime")||e.innerText||"").trim()).filter(t=>/20\\d\\d/.test(t)&&/(at \\d|lúc|ago|trước|T\\d\\d:)/.test(t)&&t.length<80))].slice(0,3),'
    'imgs:[...document.querySelectorAll("img")].filter(i=>i.naturalWidth>300&&!/giphy|emoji|profile/.test(i.src)).map(i=>{const ss=(i.srcset||"").split(",")'
    '.map(s=>s.trim().split(" ")).filter(x=>x[0]);ss.sort((a,b)=>parseInt(b[1])-parseInt(a[1]));return ss.length?ss[0][0]:i.src}).slice(0,%d)})'
)


def _seen_path(lp):
    return os.path.join(config.SEEN_DIR, hashlib.md5(lp.split("?")[0].encode()).hexdigest())


def build_query(mode, row, real, month, year):
    name, fb = row["Nghệ sĩ"], row["Facebook"]
    if mode == "fb":
        return f"{fb} lịch trình tháng {month} năm {year}" if fb else None
    if mode == "name":
        return f"{name} lịch trình tháng {month}"
    if mode == "real":
        return f"{real[name]} lịch trình tháng {month}" if name in real else None
    raise ValueError(mode)


def pick_candidates(results, row, real_name, mf):
    """Lọc kết quả Google trước khi mở bài: có từ khoá lịch, đúng tháng, đúng người."""
    name, fb = row["Nghệ sĩ"], row["Facebook"]
    handle = norm(fb.rstrip("/").split("/")[-1].split("?")[0]) if fb else ""
    out, seen = [], set()
    for i, x in enumerate(results):
        t, lp = norm(x["t"]), x["lp"]
        if lp in seen or not title_has_keyword(t) or not mf.month_ok(x["t"]):
            continue
        if name_ok(x["t"], name) or (real_name and name_ok(x["t"], real_name)) or (len(handle) > 3 and handle in norm(lp)):
            seen.add(lp)
            out.append((i, x))
    return out


def crawl(start, end, mode, out_dir, session="default", profile=None, month=None, year=None, only=None):
    month, year = month or config.MONTH, year or config.YEAR
    mf = MonthFilter(month, year)
    os.makedirs(out_dir, exist_ok=True)
    rows = data.load_artists()[start:end]
    real = data.real_name_map()
    br = Browser(session, profile)
    for k, r in enumerate(rows):
        idx, name, slug = start + k, r["Nghệ sĩ"], r["slug"]
        if only and name not in only:
            continue
        q = build_query(mode, r, real, month, year)
        if not q:
            continue
        url = "https://www.google.com/search?" + urllib.parse.urlencode({"q": q, "udm": 2, "hl": config.LANG})
        br.open_checked(url, f"#{idx + 1} {name}")
        res = br.eval(JS_RESULTS % config.MAX_RESULTS) or []
        cands = pick_candidates(res, r, real.get(name), mf)
        fresh = [(i, x) for i, x in cands if not os.path.exists(_seen_path(x["lp"]))]
        print(f"#{idx + 1} {name}: {len(cands)} ứng viên, {len(fresh)} mới", flush=True)
        out = {"artist": name, "fb": r["Facebook"], "mode": mode, "query": q, "results": res, "cands": []}
        for i, x in fresh[:config.MAX_POSTS]:
            open(_seen_path(x["lp"]), "w").write(name + "\t" + x["lp"])
            br.open_checked(x["lp"], name)
            time.sleep(config.PAGE_WAIT)
            d = br.eval(JS_POST % config.MAX_IMAGES) or {}
            if not mf.post_ok(d.get("ts", [])):
                print(f"   [{i}] bỏ: ngày đăng ngoài tháng đích {d.get('ts', [])[:1]}", flush=True)
                continue
            files = []
            for j, u in enumerate(d.get("imgs", [])):
                f = os.path.join(out_dir, f"{slug}_c{i}_{j}.jpg")
                try:
                    urllib.request.urlretrieve(u, f)
                    files.append(f)
                except Exception:
                    pass
            if not files and x.get("img", "").startswith("http"):
                f = os.path.join(out_dir, f"{slug}_c{i}_thumb.jpg")
                try:
                    urllib.request.urlretrieve(x["img"], f)
                    files.append(f)
                except Exception:
                    pass
            c = {"rank": i, "title": x["t"][:160], "lp": d.get("u", x["lp"]), "ts": d.get("ts", []),
                 "desc": d.get("desc", "")[:1500], "files": files}
            out["cands"].append(c)
            print(f"   [{i}] {c['title'][:90]} | ts={c['ts'][:1]} | {len(files)} ảnh", flush=True)
        if out["cands"]:
            json.dump(out, open(os.path.join(out_dir, f"{slug}.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        time.sleep(random.uniform(config.SLEEP_MIN, config.SLEEP_MAX))
    print("WORKER_DONE", flush=True)
