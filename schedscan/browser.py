"""Bọc agent-browser CLI: mỗi Browser là một phiên (session) với profile Chrome riêng."""
import json
import os
import subprocess
import time

from . import config, notify


class Browser:
    def __init__(self, session="default", profile=None):
        self.session = session
        self.profile = profile or os.path.join(config.PROFILES_DIR, session)
        os.makedirs(self.profile, exist_ok=True)
        self.env = dict(os.environ, AGENT_BROWSER_SESSION=session)

    def _run(self, args, timeout=60):
        try:
            return subprocess.run([config.AGENT_BROWSER] + args, capture_output=True, text=True,
                                  timeout=timeout, env=self.env).stdout
        except subprocess.TimeoutExpired:
            return ""

    def open(self, url):
        args = []
        if config.HEADED:
            args.append("--headed")
        args += ["--profile", self.profile]
        if config.CHROME_PATH:
            args += ["--executable-path", config.CHROME_PATH]
        args += ["--args", "--disable-blink-features=AutomationControlled", "open", url]
        return self._run(args)

    def url(self):
        return self._run(["get", "url"], 30).strip()

    def eval(self, js):
        r = self._run(["eval", js], 40).strip()
        try:
            v = json.loads(r)
            return json.loads(v) if isinstance(v, str) else v
        except Exception:
            return None

    def close(self):
        self._run(["close"], 20)

    def is_captcha(self):
        return "/sorry" in self.url()

    def wait_captcha(self, label=""):
        """Chặn tới khi người dùng giải captcha trong cửa sổ Chrome."""
        notify.send(f"Google bắt captcha ({self.session}) – mở Chrome giải giúp. {label}")
        print(f"CAPTCHA_WAIT session={self.session} {label}", flush=True)
        while self.is_captcha():
            time.sleep(15)
        print(f"CAPTCHA_SOLVED session={self.session}", flush=True)
        time.sleep(5)

    def open_checked(self, url, label=""):
        """Mở URL; nếu gặp captcha thì chờ giải rồi mở lại."""
        self.open(url)
        time.sleep(3)
        while self.is_captcha():
            self.wait_captcha(label)
            self.open(url)
            time.sleep(3)
