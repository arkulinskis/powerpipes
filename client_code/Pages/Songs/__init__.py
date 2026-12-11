from anvil import *

from ._anvil_designer import SongsTemplate
from ... import game


class Songs(SongsTemplate):
    """#songs: the Songbook, filtered by level, with your best stars on each song."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self._filter = "All"
        self._show()

    def _show(self):
        prog = game.progress()
        rows = []
        for s in game.content()["songs"]:
            if self._filter != "All" and s["level"] != self._filter:
                continue
            p = prog.get("song:" + s["key"]) or {}
            r = dict(s)
            r["stars"] = p.get("stars") or 0
            r["played"] = bool(p)
            rows.append(r)
        self.songs_panel.items = rows
        self.no_songs.visible = not rows
        for name, b in (("All", self.f_all), ("Easy", self.f_easy), ("Medium", self.f_medium), ("Hard", self.f_hard)):
            b.role = ["seg", "on"] if name == self._filter else ["seg"]

    def _set(self, value):
        self._filter = value
        self._show()

    @handle("f_all", "click")
    def f_all_click(self, **event_args):
        self._set("All")

    @handle("f_easy", "click")
    def f_easy_click(self, **event_args):
        self._set("Easy")

    @handle("f_medium", "click")
    def f_medium_click(self, **event_args):
        self._set("Medium")

    @handle("f_hard", "click")
    def f_hard_click(self, **event_args):
        self._set("Hard")
