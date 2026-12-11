from anvil import *

from ._anvil_designer import DayBarTemplate
from ... import state


class DayBar(DayBarTemplate):
    """Voice page: minutes sung on one of the last 14 days (item: day, minutes, h = bar height 0..100, label)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        m = float(i.get("minutes") or 0)
        self.dom_nodes["bar"].style.height = "%d%%" % max(0, min(100, int(i.get("h") or 0)))
        self.day_label.text = i.get("label") or ""
        self.classes["today"] = bool(i.get("today"))
        self.classes["zero"] = m <= 0
        state.set_attr(self, "title", "%s: %s min" % (i.get("day"), ("%.1f" % m).rstrip("0").rstrip(".")))
