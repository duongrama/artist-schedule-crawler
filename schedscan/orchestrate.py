"""Điều phối: chia danh sách cho N cửa sổ chạy song song, rồi lọc + trích.

run   : quét trọn 1 tháng (3 chế độ fb -> name -> realname -> real)
daily : chỉ bài mới (cache seen/); fb + name mỗi ngày, Chủ nhật thêm real; từ ngày 25 quét cả tháng sau
"""
import datetime
import os
import platform
import subprocess
import sys
import time

from . import config, data, notify
from .extract import extract, review


def _keep_awake():
    if platform.system() == "Darwin":
        return subprocess.Popen(["caffeinate", "-dims", "-w", str(os.getpid())])
    return None


def _sessions(n):
    return [("default" if k == 0 else f"s{k + 1}") for k in range(n)]


def _spawn(args, log_path):
    log = open(log_path, "a", encoding="utf-8")
    return subprocess.Popen([sys.executable, "-m", "schedscan"] + args, cwd=config.ROOT, stdout=log,
                            stderr=subprocess.STDOUT)


def _parallel(cmd_for_chunk, total, workers, log_dir, tag):
    workers = max(1, min(workers, total))
    size = (total + workers - 1) // workers
    procs = []
    for k, sess in enumerate(_sessions(workers)):
        a, b = k * size, min(total, (k + 1) * size)
        if a >= b:
            continue
        procs.append(_spawn(cmd_for_chunk(a, b, sess), os.path.join(log_dir, f"{tag}_{sess}.log")))
    while any(p.poll() is None for p in procs):
        time.sleep(10)


def scan_modes(modes, month, year, out_root, workers, with_realname=True):
    total = len(data.load_artists())
    dirs = []
    for mode in modes:
        if mode == "real" and with_realname:
            _parallel(lambda a, b, s: ["realname", "--start", str(a), "--end", str(b), "--session", s,
                                       "--part", os.path.join(out_root, f"realname_part_{a}.csv")],
                      total, workers, out_root, "realname")
            subprocess.run([sys.executable, "-m", "schedscan", "merge-realname", "--dir", out_root], cwd=config.ROOT)
        d = os.path.join(out_root, f"{year}-{month:02d}_{mode}")
        os.makedirs(d, exist_ok=True)
        _parallel(lambda a, b, s: ["crawl", "--start", str(a), "--end", str(b), "--session", s, "--mode", mode,
                                   "--out", d, "--month", str(month), "--year", str(year)],
                  total, workers, out_root, f"{mode}_{month}")
        print(f"{mode} xong {datetime.datetime.now():%H:%M}", flush=True)
        dirs.append(d)
    review(dirs, month, year, os.path.join(out_root, f"candidates_{year}-{month:02d}.txt"))
    extract(dirs, month, year, out_root)
    return dirs


def run_month(month, year, workers, modes=("fb", "name", "real")):
    out_root = os.path.join(config.WORK_DIR, "runs", f"{year}-{month:02d}")
    os.makedirs(out_root, exist_ok=True)
    ka = _keep_awake()
    scan_modes(modes, month, year, out_root, workers)
    subprocess.run([config.AGENT_BROWSER, "close", "--all"], capture_output=True)
    notify.send(f"Quét tháng {month}/{year} xong. Xem {out_root}")
    if ka:
        ka.terminate()


def run_daily(workers):
    today = datetime.date.today()
    out_root = os.path.join(config.WORK_DIR, "daily", today.isoformat())
    os.makedirs(out_root, exist_ok=True)
    ka = _keep_awake()
    targets = [(today.month, today.year)]
    if today.day >= 25:
        targets.append((today.month % 12 + 1, today.year + (1 if today.month == 12 else 0)))
    modes = ["fb", "name"] + (["real"] if today.isoweekday() == 7 else [])
    for m, y in targets:
        scan_modes(modes, m, y, out_root, workers)
    subprocess.run([config.AGENT_BROWSER, "close", "--all"], capture_output=True)
    n = 0
    for f in os.listdir(out_root):
        if f.startswith("candidates_"):
            n += sum(1 for l in open(os.path.join(out_root, f), encoding="utf-8") if l.startswith("## "))
    notify.send(f"Quét hằng ngày xong: {n} nghệ sĩ có bài lịch mới. Xem {out_root}")
    print(f"DAILY DONE {datetime.datetime.now():%H:%M} -> {out_root}")
    if ka:
        ka.terminate()
