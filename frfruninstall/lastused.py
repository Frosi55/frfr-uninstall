"""When each program was last opened, from records Windows and Steam already keep."""
import codecs
import ctypes
import re
import struct
import time
import uuid
import winreg
from ctypes import wintypes
from pathlib import Path

from .core import simplify
from .system import norm, steam_libraries

ASSIST = r"Software\Microsoft\Windows\CurrentVersion\Explorer\UserAssist"
LISTS = ("{CEBFF5CD-ACE2-4F4F-9178-9926F41749EA}", "{F4E57C4B-2036-45F0-A9AB-443BCFE33D9F}")
EPOCH = 11644473600
SETUP = re.compile(r"(?i)^(unins|uninstall|setup|install|update)")


def known_folder(guid):
    raw = (ctypes.c_byte * 16).from_buffer_copy(uuid.UUID(guid).bytes_le)
    pointer = ctypes.c_wchar_p()
    shell = ctypes.WinDLL("shell32")
    shell.SHGetKnownFolderPath.argtypes = [ctypes.c_void_p, wintypes.DWORD, wintypes.HANDLE, ctypes.POINTER(ctypes.c_wchar_p)]
    if shell.SHGetKnownFolderPath(ctypes.byref(raw), 0, None, ctypes.byref(pointer)) != 0:
        return None
    path = pointer.value
    ctypes.windll.ole32.CoTaskMemFree(pointer)
    return path


def decode(name, data):
    """One UserAssist value -> (path, unix time), or None."""
    if not isinstance(data, bytes) or len(data) < 68:
        return None
    stamp = struct.unpack_from("<Q", data, 60)[0]
    if not stamp:
        return None
    path = codecs.decode(name, "rot13")
    if path.startswith("{") and "}" in path:
        guid, rest = path[:path.index("}") + 1], path[path.index("}") + 1:]
        try:
            folder = known_folder(guid)
        except ValueError:
            folder = None
        if not folder:
            return None
        path = folder + rest
    return path, stamp / 1e7 - EPOCH


def launches():
    out = []
    for guid in LISTS:
        try:
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, rf"{ASSIST}\{guid}\Count") as key:
                for i in range(winreg.QueryInfoKey(key)[1]):
                    name, data, _ = winreg.EnumValue(key, i)
                    got = decode(name, data)
                    if got:
                        out.append(got)
        except OSError:
            pass
    return out


def steam_played():
    played = {}
    for library in steam_libraries():
        for manifest in (Path(library) / "steamapps").glob("appmanifest_*.acf"):
            try:
                found = re.search(r'"LastPlayed"\s+"(\d+)"', manifest.read_text(encoding="utf-8", errors="replace"))
            except OSError:
                continue
            if found and int(found[1]):
                played[manifest.stem.split("_")[1]] = int(found[1])
    return played


def match(apps, records, played):
    """id -> last time opened. Programs with no record are left out: no record does not mean unused."""
    folders = sorted(((norm(a["location"]), a["id"]) for a in apps if a["location"]), key=lambda f: -len(f[0]))
    links = {}
    for a in apps:
        links.setdefault(simplify(a["name"]), a["id"])
    out = {}

    def seen(app_id, when):
        if when <= time.time() + 86400:
            out[app_id] = max(out.get(app_id, 0), int(when))

    for path, when in records:
        file = Path(path)
        if SETUP.match(file.stem):
            continue
        if file.suffix.lower() == ".lnk":
            app_id = links.get(simplify(file.stem))
        elif file.is_absolute():
            place = norm(path)
            app_id = next((i for folder, i in folders if place.startswith(folder.rstrip("\\") + "\\")), None)
        else:
            app_id = None
        if app_id:
            seen(app_id, when)
    for a in apps:
        game = re.fullmatch(r"Steam App (\d+)", a["sub"])
        if game and game[1] in played:
            seen(a["id"], played[game[1]])
    return out


def read(apps):
    return match(apps, launches(), steam_played())
