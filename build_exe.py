"""
build_exe.py
سكربت بناء الملف التنفيذي المستقل (FlowChart_School.exe) لتطبيق PyQt5 باستخدام PyInstaller.
"""

import shutil
import subprocess
import sys
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
APP_NAME = "FlowChart_School"
MAIN_SCRIPT = ROOT_DIR / "main.py"
OUTPUT_EXE = ROOT_DIR / f"{APP_NAME}.exe"
ASSETS_DIR = ROOT_DIR / "flowchart_app" / "assets"
ICON_PATH = ASSETS_DIR / "icon.ico"


def ensure_pyinstaller():
    try:
        import PyInstaller  # noqa: F401
        return True
    except ImportError:
        print("PyInstaller is not installed. Installing now...")
        res = subprocess.run([sys.executable, "-m", "pip", "install", "pyinstaller>=6.0.0"])
        return res.returncode == 0


def build():
    if not ensure_pyinstaller():
        print("Error: Failed to install PyInstaller.")
        sys.exit(1)

    cmd = [
        sys.executable,
        "-m",
        "PyInstaller",
        "--noconfirm",
        "--onefile",
        "--windowed",
        "--clean",
        "--name",
        APP_NAME,
    ]
    if ICON_PATH.exists():
        cmd.append(f"--icon={ICON_PATH}")
    if ASSETS_DIR.exists():
        cmd.append(f"--add-data={ASSETS_DIR};flowchart_app/assets")
    cmd.append(str(MAIN_SCRIPT))
    print("Running:", " ".join(cmd))
    res = subprocess.run(cmd, cwd=str(ROOT_DIR))
    if res.returncode != 0:
        print("Build failed!")
        sys.exit(res.returncode)

    dist_exe = ROOT_DIR / "dist" / f"{APP_NAME}.exe"
    if not dist_exe.exists():
        print(f"Error: Expected executable not found at {dist_exe}")
        sys.exit(1)

    if OUTPUT_EXE.exists():
        OUTPUT_EXE.unlink()
    shutil.move(str(dist_exe), str(OUTPUT_EXE))

    # تنظيف ملفات البناء المؤقتة
    for folder in ("build", "dist"):
        p = ROOT_DIR / folder
        if p.exists():
            shutil.rmtree(p, ignore_errors=True)
    spec_file = ROOT_DIR / f"{APP_NAME}.spec"
    if spec_file.exists():
        spec_file.unlink()

    print(f"Success! Built native PyQt5 executable: {OUTPUT_EXE}")


if __name__ == "__main__":
    build()
