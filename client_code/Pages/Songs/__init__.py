from anvil import *
import anvil.js

from ._anvil_designer import SongsTemplate
from ... import game, pp


class Songs(SongsTemplate):
    """#songs: the Songbook, filtered by level, with your best stars on each song."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self._filter = "All"
        self._show()
        prog = game.progress()
        rows = []
        for h in game.content()["harmony"]:
            reg, p, own = game.region(h["city"]) or {}, prog.get("harm:" + h["key"]) or {}, prog.get("song:" + h["key"]) or {}
            rows.append({"key": h["key"], "title": h["title"], "city": reg.get("city", ""), "region": h["city"],
                         "stars": p.get("stars") or 0, "played": bool(p), "knows": bool(own.get("stars"))})
        self.harmony_panel.items = rows
        self._to = anvil.js.report_exceptions(self._to_harmony)
        anvil.js.get_dom_node(self.to_harmony).addEventListener("click", self._to)

    def _to_harmony(self, event):
        event.preventDefault()
        self.dom_nodes["harmony"].scrollIntoView(pp.js({"behavior": "smooth", "block": "start"}))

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
