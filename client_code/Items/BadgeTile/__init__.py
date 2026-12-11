from anvil import *

from ._anvil_designer import BadgeTileTemplate
from ... import pp


class BadgeTile(BadgeTileTemplate):
    """One badge: the medal in colour once earned, grey with how to earn it before."""

    def __init__(self, **properties):
        super().__init__(**properties)
        got = bool(self.item.get("got"))
        self.medal_art.content = pp.art_medal(self.item.get("medal") or "note", got)
        self.classes["locked"] = not got
        if got:
            self.how_label.text = "Earned. " + (self.item.get("how") or "")
