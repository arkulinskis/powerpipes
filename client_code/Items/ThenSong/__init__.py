import json

from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import ThenSongTemplate
from ... import game, router, state


class ThenSong(ThenSongTemplate):
    """One song's recordings, oldest first."""

    def __init__(self, **properties):
        super().__init__(**properties)
        t = self.item["takes"]
        self.title_label.text = self.item["title"]
        self.both_button.visible = len(t) > 1
        a, b = int(round(100 * (t[0].get("score") or 0))), int(round(100 * (t[-1].get("score") or 0)))
        self.say_label.text = "%s: %d%% of the notes. %s: %d%%." % (state.short_date(t[0]["day"]), a, state.short_date(t[-1]["day"]), b) \
            if len(t) > 1 else "One recording so far. Give it a few weeks."
        rows = []
        for i, x in enumerate(t):
            r = dict(x)
            r["tag"] = "Then" if i == 0 and len(t) > 1 else "Now" if i == len(t) - 1 and i else ""
            rows.append(r)
        self.takes_panel.items = rows
        self.takes_panel.add_event_handler("x-changed", self._changed)

    def _changed(self, **event_args):
        self.parent.raise_event("x-changed")

    @handle("both_button", "click")
    def both_button_click(self, **event_args):
        t, words = self.item["takes"], ["Playing then...", "Playing now..."]

        def at(i):
            self.both_button.text = words[int(i)] if 0 <= int(i) < 2 else "Play then and now"
        window.PP.takes.play(json.dumps([t[0]["id"], t[-1]["id"]]), anvil.js.report_exceptions(at))

    @handle("again_button", "click")
    def again_button_click(self, **event_args):
        game.set_job(self.item["song"], record=True)
        router.go("play", self.item["song"])
