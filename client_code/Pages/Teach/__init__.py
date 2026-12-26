from anvil import *

from ._anvil_designer import TeachTemplate
from ... import game, lifetime, pp, router, state


class Teach(TeachTemplate):
    """#teach: the teacher's homework, own songs and the form for a new homework (server_code/Studio.py checks everything)."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.new_box.visible = False
        names = [(pp.letter(m), m) for m in range(36, 89)]
        self.low_dd.items, self.high_dd.items = names, names
        self.low_dd.selected_value, self.high_dd.selected_value = 57, 72
        self.tempo_dd.items = [("Slow", "slow"), ("Normal", "normal"), ("Fast", "fast")]
        self.tempo_dd.selected_value = "normal"
        self.tries_dd.items = [(state.plural(n, "time"), n) for n in (1, 2, 3, 5, 7, 10, 14, 20)]
        self.tries_dd.selected_value = 5
        self._load()

    def _load(self):
        h = self._home = state.call("studio_home")
        self.hw_panel.items = h["homework"]
        self.no_hw.visible = not h["homework"]
        self.mel_panel.items = h["melodies"]
        self.sign_box.text = self.sign_box.text or h["signature"]
        items = [("%s (%s)" % (p["name"], p["why"]), p["key"]) for p in h["patterns"]]
        items += [("My song: " + m["title"], "mel:" + m["id"]) for m in h["melodies"]]
        items += [("Song: " + s["title"], "song:" + s["key"]) for s in game.content()["songs"]]
        items += [("Second voice: " + x["title"], "harm:" + x["key"]) for x in game.content()["harmony"]]
        self.what_dd.items = items
        self._what_changed()
        lim, full = h["limits"], h["full"]
        self.offer_button.visible = lifetime.gate_on() and not lifetime.unlocked()
        self.room_label.text = "Your studio: %d students per homework, %d open homeworks, %s." % (lim["students"], lim["open"], state.plural(lim["melodies"], "own song"))
        self.room_more.text = "The full studio holds %d students, %d homeworks and %d songs. One payment, no subscription." % (
            full["students"], full["open"], full["melodies"]) if self.offer_button.visible else "Students never pay and never need an account."

    def _what_changed(self):
        ex = ":" not in (self.what_dd.selected_value or "")
        self.low_field.visible = self.high_field.visible = self.exact_box.visible = ex
        self.song_hint.visible = not ex

    @handle("what_dd", "change")
    def what_dd_change(self, **event_args):
        self._what_changed()

    @handle("new_button", "click")
    def new_button_click(self, **event_args):
        self.new_box.visible = True
        self.new_button.visible = False
        state.focus(self.what_dd)

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.new_box.visible = False
        self.new_button.visible = True

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        if len([h for h in self._home["homework"] if not h["closed"]]) >= self._home["limits"]["open"] and not lifetime.gate("The full teacher studio"):
            return
        r = state.call("studio_save_homework", {
            "kind": self.what_dd.selected_value, "low": self.low_dd.selected_value, "high": self.high_dd.selected_value,
            "tempo": self.tempo_dd.selected_value, "tries": self.tries_dd.selected_value, "due": str(self.dom_nodes["due"].value or ""),
            "title": self.title_box.text, "teacher": self.sign_box.text, "note": self.note_box.text, "exact": bool(self.exact_box.checked)})
        if r:
            router.go("teach", r["id"])

    @handle("song_button", "click")
    def song_button_click(self, **event_args):
        if len(self._home["melodies"]) >= self._home["limits"]["melodies"] and not lifetime.gate("More of your own songs"):
            return
        router.go("melody")

    @handle("offer_button", "click")
    def offer_button_click(self, **event_args):
        lifetime.offer("The full teacher studio")
