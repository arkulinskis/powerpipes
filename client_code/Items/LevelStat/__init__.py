from anvil import *

from ._anvil_designer import LevelStatTemplate


class LevelStat(LevelStatTemplate):
    """Admin → Levels: one stop or song (plays, singers, pass rate, average stars). A low pass rate = too hard."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        self.plays_label.text = str(i.get("plays") or 0)
        self.players_label.text = str(i.get("players") or 0)
        self.pass_label.text = "%d%%" % i["pass"] if i.get("plays") else "-"
        self.stars_label.text = "%.1f" % i["avg"] if i.get("plays") else "-"
