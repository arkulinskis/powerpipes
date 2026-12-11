from anvil import *

from ._anvil_designer import SongRowTemplate
from ... import pp, router, state


class SongRow(SongRowTemplate):
    """Songbook: one song (title, where it comes from, a line about it, how hard, your best stars, Sing)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        self.level_label.text = i.get("level") or ""
        self.level_label.role = ["pp-chip", "pp-chip-" + str(i.get("level") or "").lower()]
        n = int(i.get("stars") or 0)
        self.stars_art.content = pp.art_stars(n, 18)
        self.stars_art.label = "Your best: %d of 3 stars" % n if i.get("played") else "Not sung yet"
        state.set_attr(self.sing_button, "aria-label", "Sing " + (i.get("title") or ""))

    @handle("sing_button", "click")
    def sing_button_click(self, **event_args):
        router.go("play", "song:" + self.item["key"])
