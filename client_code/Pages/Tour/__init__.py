from anvil import *

from ._anvil_designer import TourTemplate
from ...Dialogs.LevelCard import LevelCard
from ... import game, pp, router, rules, state


class Tour(TourTemplate):
    """#tour: the road through eight cities in 3D with the van where the singer is, the chosen city's five stops, and the next
    stop, the warm-up before it, stars, streak and the leaderboard beside them. Picking a stop opens its card."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self._drawn = False
        self.city = args[0] if args and game.region(args[0]) else game.region_of(game.next_stop())
        self._all = False
        self.cities_panel.add_event_handler("x-city", self._city_picked)
        self._show_side()
        self._show_city()

    def _city_picked(self, key, **event_args):
        self._go_city(key)

    def _go_city(self, key):
        self.city, self._all = key, False
        focus = state.focus_key()
        self._show_city()
        state.refocus(self.cities_panel, focus)
        self.map.draw(self._map_data())
        self.drive.show(self._drive_data())

    def _show_city(self):
        reg = game.region(self.city)
        self.city_title.text = "%s, %s" % (reg["city"], reg["st"]) if not self._all else "All forty stops"
        self.city_skill.text = "%s: %s" % (reg["title"], reg["skill"][0].lower() + reg["skill"][1:]) if not self._all else ""
        self.all_button.text = "Show one city" if self._all else "Show all 40 stops"
        prog, here = game.progress(), game.region_of(game.next_stop())
        self.cities_panel.items = [{"key": r["key"], "city": r["city"], "on": r["key"] == self.city and not self._all, "here": r["key"] == here,
                                    "stars": sum([(prog.get(lv["key"]) or {}).get("stars") or 0 for lv in r["levels"]])} for r in game.content()["regions"]]
        h = [x for x in game.content()["harmony"] if x["city"] == self.city]
        self.harm_box.visible = bool(h) and not self._all
        if h:
            self._harm = h[0]["key"]
            n = (prog.get("harm:" + self._harm) or {}).get("stars") or 0
            self.harm_label.text = "Harmony stop: " + h[0]["title"]
            self.harm_info.text = "%d of 3 stars. " % n + "You sing under the tune, the organ sings the tune." if n else "The organ sings the tune, you sing the second voice. Open any time."

    def _map_data(self):
        d = game.map_data()
        if not self._all:
            d["regions"] = [r for r in d["regions"] if r["key"] == self.city]
        return d

    def _drive_data(self):
        nxt, regs, at = game.next_stop(), game.content()["regions"], [0, 0]
        cities = []
        for i, r in enumerate(regs):
            stops = []
            for j, lv in enumerate(r["levels"]):
                st = game.status(lv["key"])
                stops.append((game.progress().get(lv["key"]) or {}).get("stars") or 0 if st != "locked" else -1)
                if lv["key"] == nxt:
                    at = [i, j]
            cities.append({"key": r["key"], "city": r["city"], "stops": stops})
        return {"cities": cities, "at": at, "chosen": [r["key"] for r in regs].index(self.city), "outfit": game.singer().get("outfit") or "scarf"}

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
        warm = game.warmed_today()
        self.warm_button.visible = not warm
        self.warm_label.text = "Warmed up today. Your voice is ready." if warm else "Five gentle minutes of breathing, humming and glides, new every day. It counts for your streak."
        self.guest_note.visible = not state.me()
        self.board_note.text = "" if state.me() else "Guests aren't shown here."
        self.board_note.visible = not state.me()

    @handle("", "show")
    def form_show(self, **event_args):
        self.map.draw(self._map_data())
        self.drive.show(self._drive_data())
        if not self._drawn:
            self._drawn = True
            self._load_board()

    @handle("drive", "pick")
    def drive_pick(self, key, **event_args):
        self._go_city(key)

    @handle("all_button", "click")
    def all_button_click(self, **event_args):
        self._all = not self._all
        self._show_city()
        self.map.draw(self._map_data())
        if self._all:
            self.map.scroll_to_current()

    @handle("harm_button", "click")
    def harm_button_click(self, **event_args):
        router.go("play", "harm:" + self._harm)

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
