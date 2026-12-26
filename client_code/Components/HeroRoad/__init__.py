from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import HeroRoadTemplate
from ... import pp

NAMES = ["do", "re", "mi", "fa", "so", "la", "ti", "high do"]


class HeroRoad(HeroRoadTemplate):
    """Eight organ pipes beside the road: play them, or sing and Pip flies on your voice. Frees the microphone when hidden."""

    def __init__(self, **properties):
        self._h, self._keys = None, None
        self._live = False
        super().__init__(**properties)

    @handle("", "show")
    def form_show(self, **event_args):
        if self._h is not None:
            return
        opts = pp.js({"outfit": "scarf"})
        opts.onNote = anvil.js.report_exceptions(self._note)
        opts.onVoice = anvil.js.report_exceptions(self._voice)
        self._h = window.PPN.hero(self.dom_nodes["scene"], opts)
        self._keys = anvil.js.report_exceptions(self._key)
        self.dom_nodes["notes"].addEventListener("keydown", self._keys)

    def tap(self, event):
        if self._h is not None:
            self._h.note(int(event.currentTarget.getAttribute("data-n")))

    def _key(self, event):
        d = {"ArrowRight": 1, "ArrowUp": 1, "ArrowLeft": -1, "ArrowDown": -1}.get(getattr(event, "key", None) or "")
        if d and self._h is not None:
            event.preventDefault()
            self._h.step(d)
            window.PPN.focus(self.dom_nodes["notes"], int(self._h.at()))

    def _note(self, i, midi, name, *args):
        window.PPN.mark(self.dom_nodes["notes"], int(i))
        if not self._live:
            self.dom_nodes["say"].textContent = "%s, %s. In a lesson you sing it back." % (NAMES[int(i)][0].upper() + NAMES[int(i)][1:], pp.letter(midi))
        self.raise_event("note", index=int(i))

    def _voice(self, midi, letter, *args):
        self.dom_nodes["say"].textContent = "You're singing %s. Slide up, slide down: Pip follows." % letter if midi else "Sing any note, low or high. Nothing is recorded."

    @handle("live_button", "click")
    def live_button_click(self, **event_args):
        if self._h is None:
            return
        r = self._h.mic()
        if r is True:
            self._live = True
            self.live_button.visible = False
            self.dom_nodes["say"].textContent = "Sing any note, low or high. Nothing is recorded."
        else:
            self.dom_nodes["say"].textContent = str(r)

    @handle("", "hide")
    def form_hide(self, **event_args):
        if self._h is not None:
            self._h.stop()
            self._h = None
            self._live = False
            self.live_button.visible = True
