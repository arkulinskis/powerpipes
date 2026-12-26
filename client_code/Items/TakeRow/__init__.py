import json

from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import TakeRowTemplate
from ... import state


class TakeRow(TakeRowTemplate):
    """One recording: play, save as a WAV file, delete."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        self._on = False
        self.tag_label.text = i.get("tag") or ""
        self.day_label.text = "%s %s" % (state.short_date(i["day"]), i["day"][:4])
        self.info_label.text = "%d%% of the notes, %d seconds" % (int(round(100 * (i.get("score") or 0))), i.get("seconds") or 0)

    @handle("play_button", "click")
    def play_button_click(self, **event_args):
        if self._on:
            window.PP.takes.stop()
            self._at(-1)
            return
        window.PP.takes.play(json.dumps([self.item["id"]]), anvil.js.report_exceptions(self._at))

    def _at(self, i):
        self._on = int(i) >= 0
        self.play_button.text = "Stop" if self._on else "Play"

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        window.PP.takes.save(self.item["id"])

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("It can't be brought back.", title="Delete this recording?", buttons=[("Cancel", False), ("Delete", True)], role="app-dialog"):
            window.PP.takes.remove(self.item["id"])
            self.parent.raise_event("x-changed")
