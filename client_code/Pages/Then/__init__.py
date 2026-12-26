import json

from anvil import *
from anvil.js import window

from ._anvil_designer import ThenTemplate
from ... import game, router, state


class Then(ThenTemplate):
    """#then: recordings the singer asked for, kept in this browser (IndexedDB, theme/assets/pp-takes.js), first beside latest."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        c = game.content()
        self.song_dd.items = [(s["title"], "song:" + s["key"]) for s in c["songs"]] + \
            [(h["title"] + ", second voice", "harm:" + h["key"]) for h in c["harmony"]]
        self.songs_panel.add_event_handler("x-changed", self._changed)
        self.empty_box.visible = False
        self.clear_button.visible = False

    @handle("", "show")
    def form_show(self, **event_args):
        self._load()

    def leave(self):
        window.PP.takes.stop()

    def _changed(self, **event_args):
        self._load()

    def _load(self):
        try:
            takes = json.loads(str(window.PP.takes.list()))
        except Exception as e:
            print("takes: %r" % (e,))
            self.problem_label.text = "This browser doesn't let pages keep recordings. Private windows often do that."
            self.problem_label.visible = True
            self.record_button.enabled = False
            return
        songs, order = {}, []
        for t in takes:
            if t["song"] not in songs:
                songs[t["song"]] = []
                order.append(t["song"])
            songs[t["song"]].append(t)
        self.songs_panel.items = [{"song": k, "title": songs[k][0]["title"], "takes": songs[k]} for k in reversed(order)]
        self.empty_box.visible = not takes
        self.clear_button.visible = len(takes) > 1

    @handle("record_button", "click")
    def record_button_click(self, **event_args):
        key = self.song_dd.selected_value
        game.set_job(key, record=True)
        router.go("play", key)

    @handle("clear_button", "click")
    def clear_button_click(self, **event_args):
        if confirm("Every recording in this browser is deleted. They can't be brought back.", title="Delete them all?",
                   buttons=[("Cancel", False), ("Delete all", True)], role="app-dialog"):
            window.PP.takes.clear()
            state.toast("Deleted", "ok")
            self._load()
