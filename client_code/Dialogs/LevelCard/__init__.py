from anvil import *

from ._anvil_designer import LevelCardTemplate
from ... import game, pp

KIND_WORDS = {"hold": "hold a note", "scale": "a scale", "echo": "sing it back", "slide": "slides", "song": "a song",
              "breath": "a long breath", "free": "free singing"}


class LevelCard(LevelCardTemplate):
    """A stop on the map: where it is, what you'll practise, your best stars. Returns True for "Sing"."""

    def __init__(self, key, **properties):
        super().__init__(**properties)
        lv = game.content()["levels"][key]
        reg = game.region(lv["region"]) or {}
        best = game.progress().get(key) or {}
        self.card_art.content = pp.art_postcard(lv["region"], False)
        self.where_label.text = "%s, %s · stop %d of 5" % (reg.get("city", ""), reg.get("st", ""), lv["n"])
        self.title_label.text = lv["title"]
        self.tip_label.text = lv.get("tip") or ""
        n = int(best.get("stars") or 0)
        self.stars_art.content = pp.art_stars(n, 24)
        self.stars_art.label = "Your best: %d of 3 stars" % n
        self.best_label.text = ("Best %d%% of the notes" % int(round(100 * (best.get("best") or 0)))) if best else "Not sung yet"
        kinds = []
        for st in lv.get("steps") or []:
            w = KIND_WORDS.get(st.get("kind"))
            if w and w not in kinds:
                kinds.append(w)
        self.steps_label.text = ("You'll practise: " + ", ".join(kinds) + ".") if kinds else ""
        self.boss_label.visible = bool(lv.get("boss"))
        self.sing_button.text = "Sing it again" if n else "Sing this stop"

    @handle("close_button", "click")
    def close_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=False)

    @handle("sing_button", "click")
    def sing_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=True)
