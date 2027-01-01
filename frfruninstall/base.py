import ctypes
import json
import os
import sys
import webbrowser
from pathlib import Path

import webview

BACKGROUND = {"light": "#F4F3EF", "dark": "#141413"}
LINKS = [
    {"id": "instagram", "url": "https://instagram.com/xgaaw", "handle": "@xgaaw"},
    {"id": "github", "url": "https://github.com/Frosi55", "handle": "Frosi55"},
]


def resource(*parts):
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent))
    return base.joinpath(*parts)


def data_dir(name):
    path = Path(os.environ.get("LOCALAPPDATA") or Path.home()) / name
    path.mkdir(parents=True, exist_ok=True)
    return path


def default_lang():
    buffer = ctypes.create_unicode_buffer(85)
    try:
        ctypes.windll.kernel32.GetUserDefaultLocaleName(buffer, 85)
    except (AttributeError, OSError):
        return "en"
    return "ar" if buffer.value.lower().startswith("ar") else "en"


class Config:
    def __init__(self, name, **options):
        self.file = data_dir(name) / "config.json"
        self.values = {"theme": "auto", "lang": default_lang(), **options}
        try:
            saved = json.loads(self.file.read_text(encoding="utf-8"))
            for key, default in self.values.items():
                if key in saved and isinstance(saved[key], type(default)):
                    self.values[key] = saved[key]
        except (OSError, ValueError, TypeError):
            pass

    def __getitem__(self, key):
        return self.values[key]

    def set(self, key, value):
        self.values[key] = value
        temp = self.file.with_suffix(".tmp")
        try:
            temp.write_text(json.dumps(self.values, ensure_ascii=False), encoding="utf-8")
            temp.replace(self.file)
        except OSError:
            pass


class BaseApi:
    def __init__(self, config, version):
        self._config = config
        self._version = version
        self._window = None

    def _extra(self):
        return {}

    def state(self):
        return {
            "theme": self._config["theme"],
            "lang": self._config["lang"],
            "version": self._version,
            "links": [{"id": link["id"], "handle": link["handle"]} for link in LINKS],
            **self._extra(),
        }

    def set_theme(self, mode):
        if mode in {"auto", "light", "dark"}:
            self._config.set("theme", mode)

    def set_lang(self, lang):
        if lang in {"en", "ar"}:
            self._config.set("lang", lang)

    def open_link(self, link_id):
        for link in LINKS:
            if link["id"] == link_id:
                webbrowser.open(link["url"])

    def _closing(self):
        pass


def start(title, api, ready=None):
    window = webview.create_window(
        title,
        str(resource("web", "index.html")),
        js_api=api,
        width=1040,
        height=740,
        min_size=(820, 560),
        background_color=BACKGROUND["dark" if api._config["theme"] == "dark" else "light"],
    )
    api._window = window
    window.events.closing += api._closing
    webview.start(ready, window if ready else None, icon=str(resource("assets", "icon.ico")))
    api._closing()
