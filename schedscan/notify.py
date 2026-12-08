"""Thông báo desktop đa nền tảng (không bắt buộc)."""
import platform
import shutil
import subprocess


def send(msg, title="Quét lịch nghệ sĩ"):
    try:
        s = platform.system()
        if s == "Darwin":
            msg_q = msg.replace('"', "'")
            subprocess.run(["osascript", "-e", f'display notification "{msg_q}" with title "{title}" sound name "Glass"'],
                           timeout=10, capture_output=True)
        elif s == "Linux" and shutil.which("notify-send"):
            subprocess.run(["notify-send", title, msg], timeout=10, capture_output=True)
    except Exception:
        pass
