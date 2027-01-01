import os
import re
import subprocess
import threading
import time
from datetime import datetime
from pathlib import Path

from . import core, lastused, system
from .base import resource
from .core import folder_size, key_exists, protected, publisher_key, remove_tree, safe_target, simplify

BUSY = {"running", "scanning", "removing"}


def measure(paths, got, stopped):
    """Sizes come from the C# helper, a few times faster. Falls back to Python if it cannot run."""
    done = 0
    tool = resource("native", "FolderSizes.exe")
    try:
        process = subprocess.Popen([str(tool)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                   creationflags=system.NO_WINDOW)
        with process:
            process.stdin.write("\n".join(paths).encode("utf-8"))
            process.stdin.close()
            for line in process.stdout:
                if stopped():
                    process.kill()
                    return
                index, size = line.split(b"\t")
                got(int(index), int(size))
                done = int(index) + 1
    except (OSError, ValueError):
        pass
    for index in range(done, len(paths)):
        if stopped():
            return
        got(index, folder_size(paths[index], stopped))


class Manager:
    def __init__(self, folder):
        self.admin = system.is_admin()
        self.backups, self.logs = Path(folder) / "backups", Path(folder) / "logs"
        self.apps, self.loading, self.sizing, self.generation = [], False, False, 0
        self.lock = threading.Lock()
        self.job = None
        self._skip = threading.Event()

    # The list

    def refresh(self):
        with self.lock:
            if self.loading:
                return
            self.loading = True
            self.generation += 1
            generation = self.generation
        threading.Thread(target=self._load, args=(generation,), daemon=True).start()

    def _load(self, generation):
        try:
            apps = core.installed_apps()
            used = lastused.read(apps)
            for app in apps:
                app["used"] = used.get(app["id"], 0)
            self.apps = apps
            self.sizing = True
        finally:
            self.loading = False
        guard = protected()
        folders = {}
        for app in apps:
            if app["location"] and os.path.isdir(app["location"]) and safe_target(app["location"], guard):
                folders.setdefault(system.norm(app["location"]), []).append(app)
        groups = list(folders.values())

        def got(index, size):
            for app in groups[index]:
                if size:
                    app["size"], app["measured"] = size, True

        measure([g[0]["location"] for g in groups], got, lambda: generation != self.generation)
        if generation == self.generation:
            self.sizing = False

    def public(self):
        keep = ("id", "name", "publisher", "version", "size", "used", "runnable")
        return {"loading": self.loading, "sizing": self.sizing, "admin": self.admin,
                "apps": [{k: a[k] for k in keep} for a in self.apps], "job": self.job_public()}

    # Removing several programs, one after the other

    def busy(self):
        return bool(self.job and self.job["phase"] in BUSY)

    def job_public(self):
        job = self.job
        if not job:
            return None
        return {
            "phase": job["phase"], "result": job["result"],
            "apps": [{"name": a["name"], "status": a["status"]} for a in job["apps"]],
            "items": [{k: v for k, v in i.items() if k != "publisher"} for i in job["items"]],
        }

    def start(self, ids):
        with self.lock:
            if self.job:
                return False
            chosen = [dict(a, status="waiting") for a in self.apps if a["id"] in set(ids)]
            if not chosen:
                return False
            self.job = {"phase": "running", "apps": chosen, "items": [], "result": None, "stop": False}
        threading.Thread(target=self._run, args=(self.job,), daemon=True).start()
        return True

    def skip(self):
        self._skip.set()

    def stop(self):
        if self.job and self.job["phase"] == "running":
            self.job["stop"] = True
            self._skip.set()

    def _run(self, job):
        for app in job["apps"]:
            if job["stop"]:
                app["status"] = "kept"
                continue
            self._skip.clear()
            if not key_exists(app):
                app["status"] = "removed"
                continue
            if not app["runnable"]:
                app["status"] = "broken"
                continue
            app["status"] = "running"
            code = core.launch_and_wait(app["uninstall"])
            if code:
                app["status"] = "kept"
                continue
            # Many uninstallers hand over to a copy of themselves, so their exit alone says nothing.
            while key_exists(app) and not self._skip.is_set():
                time.sleep(.7)
            app["status"] = "kept" if key_exists(app) else "removed"
        job["phase"] = "scanning"
        try:
            self._scan(job)
        except Exception:
            job["items"] = []
        job["phase"] = "review"

    def _scan(self, job):
        time.sleep(1)
        gone = [a for a in job["apps"] if a["status"] in ("removed", "broken")]
        others = [a for a in core.installed_apps() if a["id"] not in {g["id"] for g in gone}]
        found = {}
        for app in gone:
            for item in core.find_leftovers(app, others, self.admin):
                if app["status"] == "broken":
                    item["selected"] = False
                found.setdefault(item["path"].lower(), {**item, "app": app["name"], "publisher": app["publisher"]})
        job["items"] = list(found.values())

    def select(self, index, value):
        job = self.job
        if job and job["phase"] == "review" and isinstance(index, int) and 0 <= index < len(job["items"]):
            item = job["items"][index]
            if item["selectable"]:
                item["selected"] = bool(value)

    def remove(self):
        job = self.job
        if not job or job["phase"] != "review":
            return False
        chosen = [i for i in job["items"] if i["selected"] and i["selectable"]]
        if not chosen:
            return False
        job["phase"] = "removing"
        threading.Thread(target=self._remove, args=(job, chosen), daemon=True).start()
        return True

    def _remove(self, job, chosen):
        stamp = datetime.now().strftime("%Y-%m-%d_%H-%M-%S")
        backup = self.backups / stamp
        counter = {"freed": 0, "deleted": 0, "skipped": 0, "keys": 0}
        guard = protected()
        self.logs.mkdir(parents=True, exist_ok=True)
        with open(self.logs / f"{stamp}.txt", "w", encoding="utf-8") as log:
            for item in chosen:
                if item["kind"] == "registry":
                    item["done"] = self._remove_key(item["path"], backup, counter, log)
                    continue
                if not safe_target(item["path"], guard):
                    item["done"] = False
                    continue
                before = counter["skipped"]
                remove_tree(item["path"], log, counter)
                item["done"] = not os.path.lexists(item["path"])
                if not item["done"] and counter["skipped"] == before:
                    counter["skipped"] += 1
                parent = Path(item["path"]).parent
                if publisher_key(item["publisher"]) == simplify(parent.name) and safe_target(parent, guard):
                    try:
                        os.rmdir(parent)
                    except OSError:
                        pass
        job["result"] = {**counter, "backup": backup.exists()}
        job["phase"] = "done"

    def _remove_key(self, path, backup, counter, log):
        """A key is only deleted after it was exported."""
        reg = str(system.WINDIR / "System32" / "reg.exe")
        backup.mkdir(parents=True, exist_ok=True)
        file = backup / f"{len(list(backup.iterdir())) + 1}.reg"
        ok = system.run([reg, "export", path, str(file), "/y"], 60)[0] == 0 and file.exists()
        ok = ok and system.run([reg, "delete", path, "/f"], 60)[0] == 0
        counter["keys" if ok else "skipped"] += 1
        if ok:
            log.write(path + "\n")
        return ok

    def close(self):
        if self.busy():
            return False
        self.job = None
        self.refresh()
        return True
