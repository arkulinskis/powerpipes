from anvil import *

from ._anvil_designer import TourTemplate
from ...Dialogs.LevelCard import LevelCard
from ... import game, pp, router, rules, state


class Tour(TourTemplate):
    """#tour: the road-trip map (8 cities, 40 stops) with the next stop, stars, streak, the daily warm-up and the
    leaderboard beside it. Picking a stop opens its card; locked stops say what to do first."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self._drawn = False
        self._show_side()

    def _show_side(self):
        t = game.trip()
        key = game.next_stop()
        lv = game.content()["levels"][key]
        reg = game.region(lv["region"]) or {}
        stars = t.get("stars") or 0
        self.pip_art.content = pp.art_pip(t["singer"].get("outfit") or "scarf", "")
        self.where_label.text = "Next stop: %s, %s · %d of 5" % (reg.get("city", ""), reg.get("st", ""), lv["n"])
        self.next_title.text = lv["title"]
        self.next_tip.text = lv.get("tip") or ""
        if game.status(key) == "done":
            self.continue_button.text = "Sing the finale again"
        elif not t["progress"]:
            self.continue_button.text = "Start the trip"
        else:
            self.continue_button.text = "Sing the next stop"
        self.stars_label.text = str(stars)
        self.streak_label.text = str(t["singer"].get("streak") or 0)
        nxt = rules.next_outfit(stars)
        if nxt:
            self.outfit_label.text = "%d more stars and Pip gets the %s." % (nxt["need"] - stars, nxt["name"].lower())
        else:
            self.outfit_label.text = "Pip has every outfit. What a star."
        self.guest_note.visible = not state.me()
        self.board_note.text = "" if state.me() else "Guests aren't shown here."
        self.board_note.visible = not state.me()

    @handle("", "show")
    def form_show(self, **event_args):
        self.map.draw(game.map_data())
        if not self._drawn:
            self._drawn = True
            self.map.scroll_to_current()
            self._load_board()

    def _load_board(self):
        r = state.call_quiet("get_board") or {}
        rows = r.get("rows") or []
        self.board_panel.items = rows
        self.board_empty.visible = not rows

    @handle("map", "pick")
    def map_pick(self, key, **event_args):
        if game.status(key) == "locked":
            pp.jingle("nope")
            state.toast("That stop is still ahead on the road. Earn a star on the stop before it first.")
            return
        pp.jingle("pop")
        if alert(LevelCard(key), buttons=[], role="app-dialog", dismissible=True):
            router.go("play", key)

    @handle("continue_button", "click")
    def continue_button_click(self, **event_args):
        router.go("play", game.next_stop())

    @handle("warm_button", "click")
    def warm_button_click(self, **event_args):
        router.go("play", "warmup")
