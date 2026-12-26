import json

from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import NoteEditorTemplate
from ... import pp


class NoteEditor(NoteEditorTemplate):
    """Tap a note to change it, or add notes from the row of names. Notes are [[rel | None, beats, word, None], ...]."""

    def __init__(self, **properties):
        self._e = None
        super().__init__(**properties)

    def load(self, notes, bpm=90):
        self.clear()
        opts = pp.js({"notes": notes or [], "bpm": bpm, "do": 60})
        opts.onChange = anvil.js.report_exceptions(self._changed)
        self._e = window.PP.NoteEditor(self.dom_nodes["host"], opts)

    def _changed(self, *args):
        self.raise_event("change")

    def set_bpm(self, bpm):
        if self._e is not None:
            self._e.setBpm(bpm)

    def notes(self):
        return json.loads(str(self._e.notes())) if self._e is not None else []

    def clear(self):
        if self._e is not None:
            self._e.destroy()
            self._e = None

    @handle("", "hide")
    def form_hide(self, **event_args):
        if self._e is not None:
            self._e.stop()
