import codecs
import os
import struct
import subprocess
import sys
import tempfile
import time
import unittest
import winreg
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from frfruninstall import core, lastused, manager, system

KEY = rf"{core.UNINSTALL}\FrFrSelfTest"
NAME = "FrFr SelfTest Zebra"


def assist(path, when):
    data = bytearray(72)
    struct.pack_into("<Q", data, 60, int((when + lastused.EPOCH) * 1e7))
    return codecs.encode(path, "rot13"), bytes(data)


def app(name, location="", sub="x"):
    return {"id": name, "name": name, "location": location, "sub": sub}


class LastUsed(unittest.TestCase):
    def test_decode(self):
        path, when = lastused.decode(*assist(r"{6D809377-6AF0-444B-8957-A3773F02200E}\App\a.exe", 1_700_000_000))
        self.assertTrue(path.lower().endswith(r"program files\app\a.exe"))
        self.assertAlmostEqual(when, 1_700_000_000, delta=1)
        self.assertIsNone(lastused.decode("x", bytes(72)))
        self.assertIsNone(lastused.decode("x", b"short"))

    def test_match(self):
        apps = [app("Steam", r"C:\Steam"), app("Game", r"C:\Steam\steamapps\common\Game", "Steam App 7"), app("Other", r"C:\Other"), app("Zed 1.2.3")]
        records = [(r"C:\Steam\steam.exe", 100), (r"C:\Steam\steamapps\common\Game\g.exe", 200), (r"C:\Other\unins000.exe", 300),
                   (r"C:\Menu\Zed.lnk", 400), (r"C:\Steam2\x.exe", 500)]
        self.assertEqual(lastused.match(apps, records, {"7": 250}), {"Steam": 100, "Game": 250, "Zed 1.2.3": 400})


class Sizes(unittest.TestCase):
    def test_helper_matches_python(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder) / "مجلد تجربة"
            deep = root.joinpath(*["d" * 60] * 3)
            deep.mkdir(parents=True)
            (root / "a.bin").write_bytes(b"x" * 12345)
            (deep / "ب.bin").write_bytes(b"x" * 777)
            subprocess.run(["cmd", "/c", "mklink", "/J", str(root / "loop"), str(root)], capture_output=True)
            got = {}
            manager.measure([str(root), str(root / "missing")], got.__setitem__, lambda: False)
            self.assertEqual(got, {0: 13122, 1: 0})
            self.assertEqual(core.folder_size(root), 13122)


class WholeRun(unittest.TestCase):
    """Uninstalls a made-up program that exists only for this test."""

    def setUp(self):
        data = tempfile.TemporaryDirectory()
        self.addCleanup(data.cleanup)
        self.data = Path(data.name)
        self.left = system.LOCAL / NAME
        self.left.mkdir()
        (self.left / "junk.txt").write_text("x" * 5000)
        self.addCleanup(lambda: self.left.exists() and core.remove_tree(self.left, open(os.devnull, "w"), {"freed": 0, "deleted": 0, "skipped": 0}))
        self.addCleanup(lambda: [self.drop(k) for k in (KEY, rf"Software\{NAME}")])

    def drop(self, key):
        try:
            winreg.DeleteKey(winreg.HKEY_CURRENT_USER, key)
        except FileNotFoundError:
            pass

    def register(self, command):
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, KEY) as key:
            winreg.SetValueEx(key, "DisplayName", 0, winreg.REG_SZ, NAME)
            winreg.SetValueEx(key, "UninstallString", 0, winreg.REG_SZ, command)
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, rf"Software\{NAME}") as key:
            winreg.SetValueEx(key, "a", 0, winreg.REG_SZ, "b")

    def run_job(self, skip=False):
        m = manager.Manager(self.data)
        m.apps = [dict(a, used=0) for a in core.installed_apps()]
        self.assertTrue(m.start([next(a["id"] for a in m.apps if a["name"] == NAME)]))
        self.assertFalse(m.start(["anything"]))
        end = time.time() + 30
        while m.job["phase"] != "review" and time.time() < end:
            if skip:
                time.sleep(1)
                m.skip()
            time.sleep(.1)
        return m

    def test_remove_with_leftovers(self):
        reg = system.WINDIR / "System32" / "reg.exe"
        self.register(f'"{reg}" delete "HKCU\\{KEY}" /f')
        m = self.run_job()
        self.assertEqual(m.job["apps"][0]["status"], "removed")
        paths = {i["path"] for i in m.job["items"]}
        self.assertEqual(paths, {str(self.left), rf"HKCU\Software\{NAME}"})
        self.assertTrue(self.left.exists(), "nothing goes before approval")
        self.assertTrue(m.remove())
        while m.job["phase"] != "done":
            time.sleep(.1)
        self.assertFalse(self.left.exists())
        self.assertEqual((m.job["result"]["deleted"], m.job["result"]["keys"], m.job["result"]["skipped"]), (1, 1, 0))
        saved = next((self.data / "backups").rglob("*.reg")).read_text("utf-16")
        self.assertIn(NAME, saved)

    def test_cancelled_uninstaller_leaves_everything(self):
        self.register(f'"{system.WINDIR / "System32" / "whoami.exe"}"')
        m = self.run_job(skip=True)
        self.assertEqual(m.job["apps"][0]["status"], "kept")
        self.assertEqual(m.job["items"], [])
        self.assertTrue(self.left.exists())

    def test_missing_uninstaller_selects_nothing(self):
        self.register(r'"C:\nope\gone.exe"')
        m = self.run_job()
        self.assertEqual(m.job["apps"][0]["status"], "broken")
        self.assertTrue(m.job["items"])
        self.assertFalse(any(i["selected"] for i in m.job["items"]))
        self.assertFalse(m.remove())


class Guards(unittest.TestCase):
    def test_important_folders_are_refused(self):
        guard = core.protected()
        for path in (system.HOME, system.HOME / "Documents", system.LOCAL, system.WINDIR / "System32", Path("C:\\"), core.PROGRAM_FILES, system.HOME.parent):
            self.assertFalse(core.safe_target(path, guard), path)
        self.assertTrue(core.safe_target(system.LOCAL / "Some App", guard))


if __name__ == "__main__":
    unittest.main()
