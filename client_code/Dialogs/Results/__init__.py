from anvil import *

from ._anvil_designer import ResultsTemplate
from ... import game, pp, rules, state

HEADS = {3: "Showstopper!", 2: "Bravo!", 1: "You made it!", 0: "So close!"}
ADVICE = {3: "Gold pipes all the way. Pip is doing a little dance.",
          2: "Lovely singing. One more go could make it gold.",
          1: "The next stop is open. Come back any time for more stars.",
          0: "You need half the notes for a star. Listen once more, then sing a little softer and steadier."}


class Results(ResultsTemplate):
    """After a level: stars, the score, a streak, what was unlocked. "See the slide" opens the singer's own line.
    Returns "next", "again", "record", "map", "songs" or "then"."""

    def __init__(self, result, level, lines=None, **properties):
        super().__init__(**properties)
        self._lines, self._do = lines or [], level.get("do") or 60
        self.line_button.visible = bool(self._lines)
        self.view.visible = False
        r, lv = result, level
        stars = int(r.get("stars") or 0)
        outfit = game.singer().get("outfit") or "scarf"
        self.pip_art.content = pp.art_pip(outfit, "happy" if stars else "")
        self.stars_art.content = pp.art_stars(stars, 40)
        self.stars_art.label = "%d of 3 stars" % stars
        self.head_label.text = HEADS[stars]
        self.score_label.text = "You hit %d%% of the notes in %s" % (int(round(100 * (r.get("score") or 0))), lv.get("title", ""))
        self.advice_label.text = ADVICE[stars]
        best = int(round(100 * (r.get("best") or 0)))
        self.best_label.text = "New best!" if r.get("new_best") and stars else "Best %d%%" % best
        s = int(r.get("streak") or 0)
        self.streak_label.text = "%d-day streak" % s if s else ""
        self.streak_label.visible = bool(s)
        is_trip = lv.get("key") in game.content()["levels"]
        self.total_label.text = "%d stars on the trip" % (r.get("total_stars") or 0)
        self.total_label.visible = is_trip
        parts = []
        names = dict([(o[0], o[1]) for o in rules.OUTFITS])
        for o in r.get("new_outfits") or []:
            parts.append("New outfit for Pip: " + names.get(o, o))
        for c in r.get("new_cities") or []:
            reg = game.region(c) or {}
            parts.append("Postcard from " + reg.get("city", c))
        bnames = dict([(b[0], b[1]) for b in rules.BADGES])
        for b in r.get("new_badges") or []:
            parts.append("Badge: " + bnames.get(b, b))
        self.unlocks_label.text = "\n".join(parts)
        self.unlocks_box.visible = bool(parts)
        nxt = r.get("next_outfit")
        self.next_outfit_label.text = ("%d more stars for the %s" % (nxt["need"] - (r.get("total_stars") or 0), nxt["name"])
                                       if nxt and is_trip else "")
        self.next_outfit_label.visible = bool(self.next_outfit_label.text)
        self._kind = "trip" if is_trip else "songs" if str(lv.get("key", ""))[:5] in ("song:", "harm:") else "warmup"
        self.record_button.visible = self._kind == "songs"
        if self._kind == "trip":
            self.next_button.visible = stars >= 1
        elif self._kind == "songs":
            self.next_button.text = "Songbook"
        else:
            self.next_button.text = "Now the next stop"
            self.advice_label.text = "Your voice is awake. Start gently and drink something."
        if stars:
            pp.jingle("win" if stars == 3 else "ok")
        else:
            pp.jingle("nope")
        state.live(self.head_label)

    @handle("line_button", "click")
    def line_button_click(self, **event_args):
        self.view.visible = not self.view.visible
        self.line_button.text = "Hide my line" if self.view.visible else "See the slide"
        if self.view.visible:
            self.view.show(self._lines, self._do, game.settings())
        else:
            self.view.clear()

    @handle("record_button", "click")
    def record_button_click(self, **event_args):
        self.raise_event("x-close-alert", value="record")

    @handle("map_button", "click")
    def map_button_click(self, **event_args):
        self.raise_event("x-close-alert", value="map")

    @handle("again_button", "click")
    def again_button_click(self, **event_args):
        self.raise_event("x-close-alert", value="again")

    @handle("next_button", "click")
    def next_button_click(self, **event_args):
        self.raise_event("x-close-alert", value="songs" if self._kind == "songs" else "next")
