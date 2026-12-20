"""
main.py
المشغل الرئيسي لتطبيق "مُخطِّط" (تطبيق المخططات الانسيابية التعليمي للمرحلة الإعدادية)
يقوم بتشغيل خادم محلي خفيف وفتح التطبيق في نافذة سطح مكتب مستقلة (App Window)
مع حفظ إعدادات المعلم وتمارينه على القرص الصلب للحاسوب المدرسي.
"""

import json
import os
import socket
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def get_base_dir() -> Path:
    """الحصول على مسار ملفات الواجهة سواء أثناء التطوير أو داخل ملف .exe المدمج"""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(sys._MEIPASS) / "app"
    return Path(__file__).resolve().parent / "app"


def get_data_dir() -> Path:
    """مسار حفظ إعدادات المعلم والتمارين على جهاز المدرسة"""
    if getattr(sys, "frozen", False):
        exe_dir = Path(sys.executable).resolve().parent
    else:
        exe_dir = Path(__file__).resolve().parent

    # نحاول الحفظ بجانب الملف التنفيذي ليسهل نقل الإعدادات، وإلا في مجلد المستخدم
    test_file = exe_dir / ".write_test"
    try:
        test_file.write_text("ok", encoding="utf-8")
        test_file.unlink()
        return exe_dir
    except Exception:
        fallback = Path(os.environ.get("APPDATA", Path.home())) / "FlowChart_School"
        fallback.mkdir(parents=True, exist_ok=True)
        return fallback


APP_DIR = get_base_dir()
CONFIG_FILE = get_data_dir() / "school_config.json"


class FlowChartRequestHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(APP_DIR), **kwargs)

    def log_message(self, format, *args):
        # كتم رسائل السجل غير الضرورية في النسخة التنفيذية
        pass

    def do_GET(self):
        if self.path == "/api/config":
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            if CONFIG_FILE.exists():
                try:
                    data = CONFIG_FILE.read_text(encoding="utf-8")
                    self.wfile.write(data.encode("utf-8"))
                    return
                except Exception:
                    pass
            self.wfile.write(b"{}")
            return
        super().do_GET()

    def do_POST(self):
        if self.path == "/api/config":
            length = int(self.headers.get("Content-Length", 0))
            raw_body = self.rfile.read(length).decode("utf-8")
            try:
                parsed = json.loads(raw_body)
                CONFIG_FILE.write_text(
                    json.dumps(parsed, ensure_ascii=False, indent=2),
                    encoding="utf-8"
                )
                self.send_response(200)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.end_headers()
                self.wfile.write(b'{"ok": true}')
            except Exception as e:
                self.send_response(400)
                self.end_headers()
                self.wfile.write(json.dumps({"ok": False, "error": str(e)}).encode("utf-8"))
            return
        self.send_response(404)
        self.end_headers()


def find_preferred_port(preferred: int = 18420) -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        if s.connect_ex(("127.0.0.1", preferred)) != 0:
            return preferred
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def find_desktop_app_browser() -> str | None:
    """البحث عن Microsoft Edge أو Chrome لفتح التطبيق في نافذة برنامج مستقلة بدون أشرطة متصفح"""
    candidates = [
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
        os.path.expandvars(r"%LocalAppData%\Microsoft\Edge\Application\msedge.exe"),
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        os.path.expandvars(r"%LocalAppData%\Google\Chrome\Application\chrome.exe"),
    ]
    for path in candidates:
        if os.path.isfile(path):
            return path
    return None


def main():
    port = find_preferred_port(18420)
    server = ThreadingHTTPServer(("127.0.0.1", port), FlowChartRequestHandler)
    server_thread = threading.Thread(target=server.serve_forever, daemon=True)
    server_thread.start()

    url = f"http://127.0.0.1:{port}/index.html"
    browser_exe = find_desktop_app_browser()

    if browser_exe:
        try:
            # إنشاء ملف تعريف مخصص للنافذة حتى تعمل كنافذة برنامج سطح مكتب مستقلة تماماً
            profile_dir = get_data_dir() / ".app_window_profile"
            profile_dir.mkdir(parents=True, exist_ok=True)
            proc = subprocess.Popen([
                browser_exe,
                f"--app={url}",
                f"--user-data-dir={profile_dir}",
                "--window-size=1340,840",
                "--disable-extensions",
                "--no-first-run",
                "--no-default-browser-check"
            ])
            proc.wait()
            server.shutdown()
            return
        except Exception:
            pass

    # في حال عدم توفر Edge/Chrome في وضع النافذة المستقلة، نفتحه في المتصفح الافتراضي
    webbrowser.open(url)
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        server.shutdown()


if __name__ == "__main__":
    main()
