import ctypes
import os
import re
import string
import subprocess
import sys
import winreg
from pathlib import Path

NO_WINDOW = 0x08000000
REPARSE_POINT = 0x400


def env_path(name, fallback):
    value = os.environ.get(name)
    return Path(value) if value else Path(fallback)


HOME = Path.home()
LOCAL = env_path("LOCALAPPDATA", HOME / "AppData" / "Local")
ROAMING = env_path("APPDATA", HOME / "AppData" / "Roaming")
WINDIR = env_path("WINDIR", r"C:\Windows")
PROGRAMDATA = env_path("PROGRAMDATA", r"C:\ProgramData")
SYSTEM_DRIVE = (os.environ.get("SystemDrive") or "C:") + "\\"


def is_admin():
    try:
        return bool(ctypes.windll.shell32.IsUserAnAdmin())
    except (AttributeError, OSError):
        return False


def run(args, timeout=600):
    try:
        done = subprocess.run(
            args,
            capture_output=True,
            timeout=timeout,
            creationflags=NO_WINDOW,
            stdin=subprocess.DEVNULL,
        )
    except (OSError, subprocess.SubprocessError):
        return -1, ""
    raw = done.stdout or b""
    for encoding in ("utf-8", "mbcs"):
        try:
            return done.returncode, raw.decode(encoding)
        except (UnicodeDecodeError, LookupError):
            continue
    return done.returncode, raw.decode("utf-8", "replace")


def relaunch_as_admin():
    if getattr(sys, "frozen", False):
        exe, params = sys.executable, ""
    else:
        exe, params = sys.executable, f'"{Path(sys.argv[0]).resolve()}"'
    result = ctypes.windll.shell32.ShellExecuteW(None, "runas", exe, params, None, 1)
    return result > 32


def norm(path):
    return os.path.normcase(os.path.abspath(str(path)))


def inside(path, bases):
    p = norm(path)
    for base in bases:
        if p == base or p.startswith(base.rstrip("\\") + "\\"):
            return True
    return False


def fixed_drives():
    mask = ctypes.windll.kernel32.GetLogicalDrives()
    out = []
    for i, letter in enumerate(string.ascii_uppercase):
        if mask >> i & 1:
            root = f"{letter}:\\"
            if ctypes.windll.kernel32.GetDriveTypeW(root) == 3:
                out.append(root)
    return out


def steam_dir():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Valve\Steam") as key:
            value, _ = winreg.QueryValueEx(key, "SteamPath")
            return Path(value.replace("/", "\\"))
    except OSError:
        fallback = Path(os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)")) / "Steam"
        return fallback if fallback.exists() else None


def steam_libraries():
    root = steam_dir()
    if not root:
        return []
    libs = {norm(root): root}
    try:
        text = (root / "steamapps" / "libraryfolders.vdf").read_text(encoding="utf-8", errors="replace")
        for match in re.findall(r'"path"\s+"([^"]+)"', text):
            path = Path(match.replace("\\\\", "\\"))
            libs.setdefault(norm(path), path)
    except OSError:
        pass
    return list(libs.values())
