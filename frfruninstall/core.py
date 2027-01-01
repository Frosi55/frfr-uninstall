import ctypes
import os
import re
import stat
import winreg
from ctypes import wintypes
from pathlib import Path

from . import system
from .system import HOME, LOCAL, PROGRAMDATA, REPARSE_POINT, ROAMING, WINDIR, fixed_drives, inside, norm, steam_libraries

UNINSTALL = r"SOFTWARE\Microsoft\Windows\CurrentVersion\Uninstall"
VIEWS = [
    ("HKLM", winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_64KEY, r"HKLM\SOFTWARE"),
    ("HKLM32", winreg.HKEY_LOCAL_MACHINE, winreg.KEY_WOW64_32KEY, r"HKLM\SOFTWARE\WOW6432Node"),
    ("HKCU", winreg.HKEY_CURRENT_USER, 0, r"HKCU\Software"),
]
GENERIC = {
    "microsoft", "windows", "common", "commonfiles", "programs", "program", "packages", "package", "temp", "cache",
    "data", "users", "user", "system", "shared", "app", "apps", "application", "update", "updater", "installer",
    "setup", "tools", "tool", "driver", "drivers", "games", "game", "launcher", "software", "classes", "policies",
    "runtime", "redistributable", "client", "service", "services", "helper", "plugins", "plugin", "google",
}
SUFFIXES = r"(incorporated|corporation|company|limited|gmbh|inc|llc|ltd|corp|co|sa|ag|bv|srl)$"


def shell_folder(csidl):
    buf = ctypes.create_unicode_buffer(260)
    if ctypes.windll.shell32.SHGetFolderPathW(None, csidl, None, 0, buf) == 0 and buf.value:
        return Path(buf.value)
    return None


PROGRAM_FILES = shell_folder(0x26) or Path(r"C:\Program Files")
PROGRAM_FILES_X86 = shell_folder(0x2A) or Path(r"C:\Program Files (x86)")
LOCAL_LOW = HOME / "AppData" / "LocalLow"
DESKTOP = shell_folder(0x10) or HOME / "Desktop"
PUBLIC_DESKTOP = shell_folder(0x19) or Path(r"C:\Users\Public\Desktop")
START_MENU = shell_folder(0x02) or ROAMING / "Microsoft" / "Windows" / "Start Menu" / "Programs"
COMMON_START_MENU = shell_folder(0x17) or PROGRAMDATA / "Microsoft" / "Windows" / "Start Menu" / "Programs"
ADMIN_BASES = [PROGRAM_FILES, PROGRAM_FILES_X86, PROGRAMDATA, COMMON_START_MENU, PUBLIC_DESKTOP]
SEARCH_BASES = [PROGRAM_FILES, PROGRAM_FILES_X86, PROGRAMDATA, ROAMING, LOCAL, LOCAL_LOW, LOCAL / "Programs"]


def other_drive_bases():
    return [Path(d) / name for d in fixed_drives() if norm(d) != norm(Path(PROGRAM_FILES).anchor)
            for name in ("Program Files", "Program Files (x86)")]


def search_bases():
    return SEARCH_BASES + other_drive_bases()


def protected():
    paths = [
        WINDIR, PROGRAM_FILES, PROGRAM_FILES_X86, PROGRAM_FILES / "Common Files", PROGRAM_FILES_X86 / "Common Files",
        PROGRAMDATA, PROGRAMDATA / "Microsoft", HOME, HOME.parent, HOME.parent / "Public", LOCAL, ROAMING, LOCAL_LOW,
        LOCAL / "Microsoft", ROAMING / "Microsoft", LOCAL / "Programs", LOCAL / "Temp", LOCAL / "Packages",
        DESKTOP, PUBLIC_DESKTOP, START_MENU, COMMON_START_MENU, HOME / "Documents", HOME / "Downloads",
        HOME / "Pictures", HOME / "Music", HOME / "Videos", HOME / "OneDrive",
        *[Path(d) for d in fixed_drives()],
        *other_drive_bases(),
        *[p for lib in steam_libraries() for p in (lib, lib / "steamapps", lib / "steamapps" / "common")],
    ]
    return {norm(p) for p in paths}


def safe_target(path, guard):
    n = norm(path)
    if n in guard or len(Path(n).parts) < 2:
        return False
    if inside(n, [norm(WINDIR)]):
        return False
    return not any(p != n and inside(p, [n]) for p in guard)


def needs_admin(path):
    return inside(path, [norm(b) for b in ADMIN_BASES])


def simplify(text):
    t = (text or "").lower()
    t = re.sub(r"\((?:x64|x86|64-bit|32-bit|64 bit|32 bit|amd64|arm64|user|machine)\)", " ", t)
    t = re.sub(r"\b(?:x64|x86|64-bit|32-bit|amd64|arm64)\b", " ", t)
    t = re.sub(r"\bv?\d+(?:\.\d+)+\b.*$", " ", t)
    return re.sub(r"[^a-z0-9\u0600-\u06ff]+", "", t)


def publisher_key(text):
    t = simplify(text)
    previous = None
    while t and t != previous:
        previous = t
        t = re.sub(SUFFIXES, "", t)
    return t if len(t) >= 3 and t not in GENERIC else ""


def read_values(key):
    out = {}
    i = 0
    while True:
        try:
            name, value, _ = winreg.EnumValue(key, i)
        except OSError:
            return out
        out[name] = value
        i += 1


def subkeys(key):
    out = []
    i = 0
    while True:
        try:
            out.append(winreg.EnumKey(key, i))
        except OSError:
            return out
        i += 1


def open_key(root, path, flags):
    return winreg.OpenKey(root, path, 0, winreg.KEY_READ | flags)


def key_exists(app):
    view = next(v for v in VIEWS if v[0] == app["hive"])
    try:
        with open_key(view[1], f"{UNINSTALL}\\{app['sub']}", view[2]):
            return True
    except OSError:
        return False


def split_command(cmd):
    cmd = os.path.expandvars((cmd or "").strip())
    if cmd.startswith('"'):
        end = cmd.find('"', 1)
        if end > 0:
            return cmd[1:end], cmd[end + 1:].strip()
    match = re.match(r"(?i)(.+?\.exe)(\s+.*)?$", cmd)
    if match:
        return match.group(1), (match.group(2) or "").strip()
    parts = cmd.split(" ", 1)
    return parts[0], parts[1] if len(parts) > 1 else ""


def is_msi(file):
    return Path(file).name.lower() in {"msiexec", "msiexec.exe"}


def guess_location(values):
    for field in ("DisplayIcon", "UninstallString"):
        file, _ = split_command(str(values.get(field) or "").split(",")[0])
        if not file or is_msi(file):
            continue
        folder = Path(file).parent
        if folder.name and folder.exists() and not inside(folder, [norm(WINDIR)]):
            return str(folder)
    return ""


def installed_apps():
    apps = {}
    for hive, root, flags, _ in VIEWS:
        try:
            base = open_key(root, UNINSTALL, flags)
        except OSError:
            continue
        with base:
            for sub in subkeys(base):
                try:
                    with open_key(root, f"{UNINSTALL}\\{sub}", flags) as key:
                        values = read_values(key)
                except OSError:
                    continue
                name = str(values.get("DisplayName") or "").strip()
                uninstall = str(values.get("UninstallString") or "").strip()
                if not name or not uninstall or values.get("SystemComponent") == 1 or values.get("ParentKeyName"):
                    continue
                if str(values.get("ReleaseType") or "") in {"Update", "Hotfix", "Security Update"}:
                    continue
                location = str(values.get("InstallLocation") or "").strip().strip('"').rstrip("\\")
                if not location or not os.path.isdir(location):
                    location = guess_location(values)
                file, _ = split_command(uninstall)
                estimated = values.get("EstimatedSize")
                app = {
                    "id": f"{hive}|{sub}",
                    "hive": hive,
                    "sub": sub,
                    "name": name,
                    "publisher": str(values.get("Publisher") or "").strip(),
                    "version": str(values.get("DisplayVersion") or "").strip(),
                    "date": str(values.get("InstallDate") or "").strip(),
                    "location": location,
                    "drive": Path(location).anchor.upper() if location else system.SYSTEM_DRIVE.upper(),
                    "uninstall": uninstall,
                    "runnable": is_msi(file) or os.path.isfile(file),
                    "size": estimated * 1024 if isinstance(estimated, int) and estimated > 0 else 0,
                    "measured": False,
                }
                dedupe = (simplify(name), app["version"], norm(location) if location else "")
                apps.setdefault(dedupe, app)
    return sorted(apps.values(), key=lambda a: a["name"].lower())


def folder_size(path, stop=lambda: False):
    total = 0
    stack = [str(path)]
    while stack and not stop():
        current = stack.pop()
        try:
            with os.scandir(current) as entries:
                for entry in entries:
                    try:
                        info = entry.stat(follow_symlinks=False)
                    except OSError:
                        continue
                    if info.st_file_attributes & REPARSE_POINT:
                        continue
                    if stat.S_ISDIR(info.st_mode):
                        stack.append(entry.path)
                    else:
                        total += info.st_size
        except OSError:
            pass
    return total


def remove_tree(path, log, counter):
    root = str(path)
    try:
        info = os.lstat(root)
    except FileNotFoundError:
        return
    except OSError:
        counter["skipped"] += 1
        return
    if not stat.S_ISDIR(info.st_mode) or info.st_file_attributes & REPARSE_POINT:
        remove_file(root, info, log, counter)
        return
    dirs = [root]
    stack = [root]
    while stack:
        current = stack.pop()
        try:
            with os.scandir(current) as entries:
                listing = list(entries)
        except OSError:
            counter["skipped"] += 1
            continue
        for entry in listing:
            try:
                info = entry.stat(follow_symlinks=False)
            except OSError:
                counter["skipped"] += 1
                continue
            if info.st_file_attributes & REPARSE_POINT:
                try:
                    if stat.S_ISDIR(info.st_mode):
                        os.rmdir(entry.path)
                    else:
                        os.remove(entry.path)
                except OSError:
                    counter["skipped"] += 1
                continue
            if stat.S_ISDIR(info.st_mode):
                dirs.append(entry.path)
                stack.append(entry.path)
            else:
                remove_file(entry.path, info, log, counter)
    for d in sorted(dirs, key=lambda p: p.count("\\"), reverse=True):
        try:
            os.rmdir(d)
        except OSError:
            pass


def remove_file(path, info, log, counter):
    try:
        if not info.st_mode & stat.S_IWRITE:
            os.chmod(path, stat.S_IWRITE)
        os.remove(path)
        counter["freed"] += info.st_size
        counter["deleted"] += 1
        log.write(path + "\n")
    except OSError:
        counter["skipped"] += 1


class ShellExecuteInfo(ctypes.Structure):
    _fields_ = [
        ("cbSize", wintypes.DWORD), ("fMask", ctypes.c_ulong), ("hwnd", wintypes.HWND),
        ("lpVerb", wintypes.LPCWSTR), ("lpFile", wintypes.LPCWSTR), ("lpParameters", wintypes.LPCWSTR),
        ("lpDirectory", wintypes.LPCWSTR), ("nShow", ctypes.c_int), ("hInstApp", wintypes.HINSTANCE),
        ("lpIDList", ctypes.c_void_p), ("lpClass", wintypes.LPCWSTR), ("hkeyClass", wintypes.HKEY),
        ("dwHotKey", wintypes.DWORD), ("hIcon", wintypes.HANDLE), ("hProcess", wintypes.HANDLE),
    ]


def launch_and_wait(command):
    file, params = split_command(command)
    if is_msi(file):
        file = str(WINDIR / "System32" / "msiexec.exe")
        params = re.sub(r"(?i)/I\s*(\{)", r"/X\1", params)
    info = ShellExecuteInfo()
    info.cbSize = ctypes.sizeof(ShellExecuteInfo)
    info.fMask = 0x40 | 0x100
    info.lpVerb = "open"
    info.lpFile = file
    info.lpParameters = params or None
    info.lpDirectory = str(Path(file).parent) if os.path.isabs(file) else None
    info.nShow = 1
    shell = ctypes.windll.shell32
    shell.ShellExecuteExW.argtypes = [ctypes.POINTER(ShellExecuteInfo)]
    if not shell.ShellExecuteExW(ctypes.byref(info)):
        return ctypes.GetLastError() or 1
    if info.hProcess:
        kernel = ctypes.windll.kernel32
        kernel.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        kernel.WaitForSingleObject(info.hProcess, 0xFFFFFFFF)
        kernel.CloseHandle(info.hProcess)
    return 0


def find_leftovers(app, others, admin):
    guard = protected()
    names = {simplify(app["name"]), simplify(re.split(r"\s[-–:|]\s", app["name"])[0])}
    if app["location"]:
        names.add(simplify(Path(app["location"]).name))
    lead = publisher_key(app["publisher"])
    if lead:
        for n in list(names):
            if n.startswith(lead):
                names.add(n[len(lead):])
    names = {n for n in names if len(n) >= 4 and n not in GENERIC}
    other_names = set()
    other_locations = []
    for o in others:
        other_names.add(simplify(o["name"]))
        if o["location"]:
            other_locations.append(norm(o["location"]))
    names -= other_names
    publisher = publisher_key(app["publisher"])
    found = {}

    def clash(path):
        n = norm(path)
        return any(inside(loc, [n]) or inside(n, [loc]) for loc in other_locations)

    def add(kind, path, source):
        n = norm(path)
        if n in found or not os.path.lexists(path) or not safe_target(path, guard) or clash(path):
            return
        if any(inside(n, [k]) for k, v in found.items() if v["kind"] != "registry"):
            return
        for k in [k for k, v in found.items() if v["kind"] != "registry" and inside(k, [n])]:
            del found[k]
        size = folder_size(path) if kind == "folder" else os.lstat(path).st_size
        found[n] = {"kind": kind, "path": str(path), "size": size, "source": source, "admin": needs_admin(path)}

    if app["location"] and os.path.isdir(app["location"]):
        add("folder", Path(app["location"]), "location")

    def match_dir(base):
        try:
            children = [p for p in Path(base).iterdir() if p.is_dir()]
        except OSError:
            return
        for child in children:
            key = simplify(child.name)
            if key in names:
                add("folder", child, "name")
            elif publisher and key == publisher:
                try:
                    for grand in child.iterdir():
                        if grand.is_dir() and simplify(grand.name) in names:
                            add("folder", grand, "name")
                except OSError:
                    pass

    for base in search_bases():
        match_dir(base)
    for menu in (START_MENU, COMMON_START_MENU):
        match_dir(menu)
        for link in Path(menu).glob("*.lnk"):
            if simplify(link.stem) in names:
                add("file", link, "name")
    for desk in (DESKTOP, PUBLIC_DESKTOP):
        for link in Path(desk).glob("*.lnk"):
            if simplify(link.stem) in names:
                add("file", link, "name")

    registry = []
    for hive, root, flags, prefix in VIEWS:
        base = "SOFTWARE" if root == winreg.HKEY_LOCAL_MACHINE else "Software"
        try:
            key = open_key(root, base, flags)
        except OSError:
            continue
        with key:
            for sub in subkeys(key):
                s = simplify(sub)
                if s in names:
                    registry.append(f"{prefix}\\{sub}")
                elif publisher and s == publisher:
                    try:
                        with open_key(root, f"{base}\\{sub}", flags) as pub:
                            for inner in subkeys(pub):
                                if simplify(inner) in names:
                                    registry.append(f"{prefix}\\{sub}\\{inner}")
                    except OSError:
                        pass
    if key_exists(app):
        prefix = next(v[3] for v in VIEWS if v[0] == app["hive"])
        registry.append(f"{prefix}\\Microsoft\\Windows\\CurrentVersion\\Uninstall\\{app['sub']}")
    for path in dict.fromkeys(registry):
        found[path.lower()] = {"kind": "registry", "path": path, "size": 0, "source": "name", "admin": path.startswith("HKLM")}

    items = list(found.values())
    for item in items:
        item["selectable"] = admin or not item["admin"]
        item["selected"] = item["selectable"]
    items.sort(key=lambda i: ({"folder": 0, "file": 1, "registry": 2}[i["kind"]], -i["size"]))
    return items
