from anvil import *

from ._anvil_designer import LeaderRowTemplate
from ... import pp, state


class LeaderRow(LeaderRowTemplate):
    """The trip's leaderboard: rank, Pip in the singer's outfit, first name + initial, streak, stars."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        self.rank_label.text = str(i.get("rank") or "")
        self.pip_art.content = pp.art_pip(i.get("outfit") or "scarf", "")
        self.name_label.text = (i.get("name") or "A singer") + (" (you)" if i.get("me") else "")
        s = int(i.get("streak") or 0)
        self.streak_label.text = ("Example singer, " if i.get("demo") else "") + (("%d-day streak" % s) if s else "no streak today" if i.get("demo") else "No streak today")
        self.stars_label.text = state.plural(int(i.get("stars") or 0), "star")
        self.classes["me"] = bool(i.get("me"))
