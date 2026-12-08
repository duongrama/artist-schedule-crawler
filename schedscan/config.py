"""Cấu hình: đọc từ biến môi trường, file `.env` ở gốc repo, rồi tới giá trị mặc định."""
import datetime
import os
import platform
import shutil

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def _load_dotenv(path):
    if not os.path.exists(path):
        return
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, v = line.split("=", 1)
        os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


_load_dotenv(os.path.join(ROOT, ".env"))


def _path(key, default):
    p = os.environ.get(key, default)
    return p if os.path.isabs(p) else os.path.join(ROOT, p)


def _detect_chrome():
    cands = {
        "Darwin": ["/Applications/Google Chrome.app/Contents/MacOS/Google Chrome"],
        "Windows": [
            os.path.expandvars(r"%ProgramFiles%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"),
            os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
        ],
    }.get(platform.system(), [])
    cands += [shutil.which(n) or "" for n in ("google-chrome", "google-chrome-stable", "chromium", "chromium-browser")]
    for c in cands:
        if c and os.path.exists(c):
            return c
    return ""  # để trống: agent-browser dùng Chromium của nó


DATA_DIR = _path("SCS_DATA_DIR", "data")
WORK_DIR = _path("SCS_WORK_DIR", "work")
ARTISTS_CSV = _path("SCS_ARTISTS_CSV", os.path.join(DATA_DIR, "artists.csv"))
REALNAMES_CSV = _path("SCS_REALNAMES_CSV", os.path.join(DATA_DIR, "real_names.csv"))
SEEN_DIR = os.path.join(WORK_DIR, "seen")
PROFILES_DIR = os.path.join(WORK_DIR, "profiles")

AGENT_BROWSER = os.environ.get("SCS_AGENT_BROWSER", "agent-browser")
CHROME_PATH = os.environ.get("SCS_CHROME_PATH") or _detect_chrome()
HEADED = os.environ.get("SCS_HEADED", "1") == "1"  # cần cửa sổ để tự giải captcha

WINDOWS = int(os.environ.get("SCS_WINDOWS", "10"))
SLEEP_MIN = float(os.environ.get("SCS_SLEEP_MIN", "12"))
SLEEP_MAX = float(os.environ.get("SCS_SLEEP_MAX", "20"))
PAGE_WAIT = float(os.environ.get("SCS_PAGE_WAIT", "3.5"))
MAX_RESULTS = int(os.environ.get("SCS_MAX_RESULTS", "20"))
MAX_POSTS = int(os.environ.get("SCS_MAX_POSTS", "6"))
MAX_IMAGES = int(os.environ.get("SCS_MAX_IMAGES", "8"))
LANG = os.environ.get("SCS_LANG", "vi")

_today = datetime.date.today()
MONTH = int(os.environ.get("SCS_MONTH", _today.month))
YEAR = int(os.environ.get("SCS_YEAR", _today.year))

for d in (DATA_DIR, WORK_DIR, SEEN_DIR, PROFILES_DIR):
    os.makedirs(d, exist_ok=True)
