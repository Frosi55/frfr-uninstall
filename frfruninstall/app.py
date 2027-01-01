import os

from . import __version__, system
from .base import BaseApi, Config, data_dir, start
from .manager import Manager


class Api(BaseApi):
    def __init__(self, config):
        super().__init__(config, __version__)
        self._manager = Manager(data_dir("FrFr Uninstall"))
        self._manager.refresh()

    def read(self):
        return self._manager.public()

    def refresh(self):
        self._manager.refresh()

    def uninstall(self, ids):
        return self._manager.start(ids) if isinstance(ids, list) else False

    def skip(self):
        self._manager.skip()

    def stop(self):
        self._manager.stop()

    def select(self, index, value):
        self._manager.select(index, value)

    def remove(self):
        return self._manager.remove()

    def close_job(self):
        return self._manager.close()

    def open_backups(self):
        self._manager.backups.mkdir(parents=True, exist_ok=True)
        os.startfile(self._manager.backups)

    def run_as_admin(self):
        if self._manager.job or not system.relaunch_as_admin():
            return False
        self._window.destroy()
        return True


def main():
    start("FrFr Uninstall", Api(Config("FrFr Uninstall")))
