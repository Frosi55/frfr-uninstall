import os
import subprocess
from pathlib import Path

NO_WINDOW = 0x08000000
SYSTEM32 = Path(os.environ.get("WINDIR") or r"C:\Windows") / "System32"


def run(args, timeout=30):
    try:
        done = subprocess.run(
            [str(a) for a in args],
            capture_output=True,
            timeout=timeout,
            creationflags=NO_WINDOW,
            stdin=subprocess.DEVNULL,
        )
    except (OSError, subprocess.SubprocessError):
        return -1, ""
    return done.returncode, (done.stdout or b"").decode("utf-8", "replace")


def powershell(script, timeout=60):
    exe = SYSTEM32 / "WindowsPowerShell" / "v1.0" / "powershell.exe"
    prefix = "[Console]::OutputEncoding=[Text.Encoding]::UTF8;$ProgressPreference='SilentlyContinue';$ErrorActionPreference='SilentlyContinue';"
    return run([exe, "-NoProfile", "-NonInteractive", "-Command", prefix + script], timeout)
