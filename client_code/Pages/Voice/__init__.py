from anvil import *

from ._anvil_designer import VoiceTemplate
from ... import game, pp, router, rules, state

NAMES = [("Do re mi", "solfege"), ("C D E", "letters"), ("No names", "off")]
TOLS = [("Relaxed", 70), ("Normal", 50), ("Strict", 30)]
GUIDES = [("Off", 0), ("Quiet", 0.25), ("Medium", 0.5), ("Loud", 0.75)]
LATENCIES = [("Short (wired)", 0.05), ("Normal", 0.12), ("Long", 0.2), ("Bluetooth", 0.3)]


class Voice(VoiceTemplate):
    """#voice: voice type and range, stats, the last 14 days, skills, Pip's wardrobe, postcards, badges, settings."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.names_dd.items = NAMES
        self.tol_dd.items = TOLS
        self.guide_dd.items = GUIDES
        self.latency_dd.items = LATENCIES
        self.outfits_panel.set_event_handler("x-pick", self._pick_outfit)
        self._show()

    def _show(self):
        v = game.voice()
        s, sm = v["singer"], v["summary"]
        outfit = s.get("outfit") or "scarf"
        self.pip_art.content = pp.art_pip(outfit, "sing")
        vt = sm.get("voice")
        low, high = s.get("low"), s.get("high")
        self.voice_name.text = vt["name"] if vt else "Voice not measured yet"
        if low and high:
            self.range_text.text = "Your range: %s to %s" % (pp.letter(low), pp.letter(high))
        else:
            self.range_text.text = "Measure it in the practice room so every song fits you."
        self.range_art.content = pp.art_range(low, high, vt["key"] if vt else None)
        self.range_art.label = self.range_text.text
        self.measure_button.text = "Measure again" if low else "Measure my range"
        self.s_stars.text = str(sm["stars"])
        self.s_passed.text = "%d of 40" % sm["passed"]
        self.s_streak.text = str(s.get("streak") or 0)
        self.s_streak_label.text = "days in a row (best %d)" % (s.get("best_streak") or 0)
        self.s_minutes.text = str(int(round(s.get("minutes") or 0)))

        days = v.get("days") or []
        top = max([d["minutes"] for d in days] + [5])
        today = pp.today()
        rows = []
        for d in days:
            rows.append({"day": d["day"], "minutes": d["minutes"], "h": int(100 * d["minutes"] / top),
                         "label": str(int(d["day"][8:10])), "today": d["day"] == today})
        self.days_panel.items = rows
        total = sum([d["minutes"] for d in days])
        if total:
            self.days_note.text = "%d minutes in two weeks. Ten minutes a day is plenty." % int(round(total))
        else:
            self.days_note.text = "Nothing yet. A few minutes a day beats an hour once a week."
        self.skills_panel.items = sm["skills"]

        have = sm["outfits"]
        self.outfits_panel.items = [{"key": o[0], "name": o[1], "need": o[2], "have": o[0] in have,
                                     "on": o[0] == outfit} for o in rules.OUTFITS]
        prog = v["progress"]
        cards = []
        for reg in game.content()["regions"]:
            passed = len([lv for lv in reg["levels"] if ((prog.get(lv["key"]) or {}).get("stars") or 0) >= 1])
            cards.append({"key": reg["key"], "city": reg["city"], "title": reg["title"], "passed": passed,
                          "done": reg["key"] in sm["cities"]})
        self.cards_panel.items = cards
        self.badges_panel.items = [{"key": b[0], "title": b[1], "how": b[2], "medal": b[3],
                                    "got": b[0] in sm["badges"]} for b in rules.BADGES]

        st = rules.clean_settings(s.get("settings"), {})
        self.names_dd.selected_value = st["names"]
        self.tol_dd.selected_value = st["tol"]
        self.guide_dd.selected_value = st["guide"]
        self.latency_dd.selected_value = st["latency"]
        self.fold_box.checked = bool(st["fold"])
        self.board_box.checked = bool(st["board"])
        self.quiet_box.checked = bool(st["quiet"])
        self.rest_check.checked = bool(st["rest"])
        self.board_box.visible = bool(state.me())

    def _pick_outfit(self, key, **event_args):
        if game.save_singer({"outfit": key}):
            pp.jingle("pop")
            self._show()

    def _save(self, k, value):
        if game.save_singer({"settings": {k: value}}):
            state.toast("Saved", "ok")

    @handle("measure_button", "click")
    def measure_button_click(self, **event_args):
        router.go("practice", "range")

    @handle("names_dd", "change")
    def names_dd_change(self, **event_args):
        self._save("names", self.names_dd.selected_value)

    @handle("tol_dd", "change")
    def tol_dd_change(self, **event_args):
        self._save("tol", self.tol_dd.selected_value)

    @handle("guide_dd", "change")
    def guide_dd_change(self, **event_args):
        self._save("guide", self.guide_dd.selected_value)

    @handle("latency_dd", "change")
    def latency_dd_change(self, **event_args):
        self._save("latency", self.latency_dd.selected_value)

    @handle("fold_box", "change")
    def fold_box_change(self, **event_args):
        self._save("fold", bool(self.fold_box.checked))

    @handle("board_box", "change")
    def board_box_change(self, **event_args):
        self._save("board", bool(self.board_box.checked))

    @handle("quiet_box", "change")
    def quiet_box_change(self, **event_args):
        self._save("quiet", bool(self.quiet_box.checked))

    @handle("rest_check", "change")
    def rest_check_change(self, **event_args):
        self._save("rest", bool(self.rest_check.checked))
