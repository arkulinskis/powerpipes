from anvil import *
from anvil.js import window

from ._anvil_designer import SlideViewTemplate
from ... import pp


class SlideView(SlideViewTemplate):
    """Your line over the notes: gold on the note, blue while sliding into it, pink beside it. Tap a note for the reason."""

    def __init__(self, **properties):
        self._v = None
        super().__init__(**properties)

    def show(self, lines, do=60, settings=None):
        self.clear()
        st = settings or {}
        self._v = window.PP.SlideView(self.dom_nodes["host"], pp.js(lines or []), pp.js(
            {"do": do or 60, "names": st.get("names", "solfege"), "fold": st.get("fold", True), "tol": st.get("tol", 60) / 100.0}))

    def clear(self):
        if self._v is not None:
            self._v.destroy()
            self._v = None

    @handle("", "hide")
    def form_hide(self, **event_args):
        self.clear()
