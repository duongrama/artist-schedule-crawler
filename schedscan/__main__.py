"""CLI: python -m schedscan <lệnh> ...

  run      --month 12 --year 2026 [--workers 10] [--modes fb,name,real]   quét trọn 1 tháng
  daily    [--workers 10]                                                 quét bài mới hôm nay
  review   DIR [DIR...] --month --year --out FILE                         lọc lại ứng viên
  extract  DIR [DIR...] --month --year --out DIR                          OCR + trích sự kiện
  schedule --time 08:00                                                   cài chạy hằng ngày (macOS/Linux)
  doctor                                                                  kiểm tra môi trường
  (nội bộ) crawl / realname / merge-realname
"""
import argparse
import os
import platform
import shutil
import subprocess
import sys

from . import config


def cmd_doctor(_):
    ok = True
    print(f"Python      : {sys.version.split()[0]}", "OK" if sys.version_info >= (3, 9) else "CẦN >= 3.9")
    ab = shutil.which(config.AGENT_BROWSER)
    print(f"agent-browser: {ab or 'KHÔNG THẤY – cài: npm install -g agent-browser && agent-browser install'}")
    ok &= bool(ab)
    print(f"Chrome      : {config.CHROME_PATH or '(không thấy – dùng Chromium của agent-browser)'}")
    print(f"artists.csv : {config.ARTISTS_CSV}", "OK" if os.path.exists(config.ARTISTS_CSV) else
          "THIẾU – copy data/artists.example.csv thành data/artists.csv")
    ok &= os.path.exists(config.ARTISTS_CSV)
    from .extract import ocr_backend
    print(f"OCR         : {ocr_backend() or 'không có (chỉ trích từ caption). Linux/Windows: cài tesseract + vie'}")
    print(f"Work dir    : {config.WORK_DIR}")
    print("=> Sẵn sàng" if ok else "=> Còn thiếu, xem ở trên")


def cmd_schedule(a):
    hh, mm = a.time.split(":")
    py, root = sys.executable, config.ROOT
    if platform.system() == "Darwin":
        plist = os.path.expanduser("~/Library/LaunchAgents/com.schedscan.daily.plist")
        path_env = os.environ.get("PATH", "/usr/local/bin:/usr/bin:/bin")
        log = os.path.join(config.WORK_DIR, "daily.log")
        open(plist, "w").write(f"""<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>Label</key><string>com.schedscan.daily</string>
<key>ProgramArguments</key><array><string>{py}</string><string>-m</string><string>schedscan</string><string>daily</string></array>
<key>WorkingDirectory</key><string>{root}</string>
<key>EnvironmentVariables</key><dict><key>PATH</key><string>{path_env}</string></dict>
<key>StartCalendarInterval</key><dict><key>Hour</key><integer>{int(hh)}</integer><key>Minute</key><integer>{int(mm)}</integer></dict>
<key>StandardOutPath</key><string>{log}</string><key>StandardErrorPath</key><string>{log}</string>
</dict></plist>""")
        subprocess.run(["launchctl", "unload", plist], capture_output=True)
        subprocess.run(["launchctl", "load", plist])
        print(f"Đã cài launchd {hh}:{mm} hằng ngày: {plist}\nGỡ: launchctl unload {plist} && rm {plist}")
    elif platform.system() == "Linux":
        line = f"{int(mm)} {int(hh)} * * * cd {root} && DISPLAY=:0 {py} -m schedscan daily >> {config.WORK_DIR}/daily.log 2>&1"
        print("Thêm dòng sau vào `crontab -e`:\n" + line)
    else:
        print("Windows: tạo Task Scheduler chạy hằng ngày:\n"
              f'schtasks /Create /SC DAILY /ST {hh}:{mm} /TN schedscan /TR "{py} -m schedscan daily" /F\n'
              f"(Start in: {root})")


def main():
    p = argparse.ArgumentParser(prog="schedscan", description="Quét lịch trình nghệ sĩ theo tháng qua Google Images")
    sp = p.add_subparsers(dest="cmd", required=True)

    def month_args(x):
        x.add_argument("--month", type=int, default=config.MONTH)
        x.add_argument("--year", type=int, default=config.YEAR)

    x = sp.add_parser("run"); month_args(x)
    x.add_argument("--workers", type=int, default=config.WINDOWS)
    x.add_argument("--modes", default="fb,name,real")
    x = sp.add_parser("daily"); x.add_argument("--workers", type=int, default=config.WINDOWS)
    x = sp.add_parser("review"); x.add_argument("dirs", nargs="+"); month_args(x); x.add_argument("--out", required=True)
    x = sp.add_parser("extract"); x.add_argument("dirs", nargs="+"); month_args(x); x.add_argument("--out", required=True)
    x = sp.add_parser("schedule"); x.add_argument("--time", default="08:00")
    sp.add_parser("doctor")
    x = sp.add_parser("crawl"); month_args(x)
    for k in ("--start", "--end"):
        x.add_argument(k, type=int, required=True)
    x.add_argument("--mode", choices=["fb", "name", "real"], required=True)
    x.add_argument("--out", required=True); x.add_argument("--session", default="default")
    x = sp.add_parser("realname")
    for k in ("--start", "--end"):
        x.add_argument(k, type=int, required=True)
    x.add_argument("--session", default="default"); x.add_argument("--part", required=True)
    x = sp.add_parser("merge-realname"); x.add_argument("--dir", required=True)

    a = p.parse_args()
    if a.cmd == "run":
        from .orchestrate import run_month
        run_month(a.month, a.year, a.workers, tuple(a.modes.split(",")))
    elif a.cmd == "daily":
        from .orchestrate import run_daily
        run_daily(a.workers)
    elif a.cmd == "review":
        from .extract import review
        review(a.dirs, a.month, a.year, a.out)
    elif a.cmd == "extract":
        from .extract import extract
        os.makedirs(a.out, exist_ok=True)
        extract(a.dirs, a.month, a.year, a.out)
    elif a.cmd == "schedule":
        cmd_schedule(a)
    elif a.cmd == "doctor":
        cmd_doctor(a)
    elif a.cmd == "crawl":
        from .crawl import crawl
        crawl(a.start, a.end, a.mode, a.out, a.session, month=a.month, year=a.year)
    elif a.cmd == "realname":
        from .realname import lookup
        lookup(a.start, a.end, a.part, a.session)
    elif a.cmd == "merge-realname":
        from .realname import merge
        merge(a.dir)


if __name__ == "__main__":
    main()
