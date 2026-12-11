from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import MirrorTemplate
from ... import pp


class Mirror(MirrorTemplate):
    """Live pitch for the practice room. The engine draws; range and breath results come back as events."""

    def __init__(self, **properties):
        self._m = None
        super().__init__(**properties)

    def running(self):
        return self._m is not None

    def start(self, mode="tuner", outfit="scarf", target=0):
        """True when the microphone is on, else the reason it isn't (shown by the page)."""
        self.stop()
        opts = pp.js({"mode": mode, "outfit": outfit or "scarf", "target": target or 0, "center": target or 60})
        opts.onRange = anvil.js.report_exceptions(lambda lo, hi, *a: self.raise_event("range", low=int(lo), high=int(hi)))
        opts.onBreath = anvil.js.report_exceptions(lambda s, *a: self.raise_event("breath", seconds=float(s)))
        self._m = window.PP.Mirror(self.dom_nodes["host"], opts)
        r = self._m.start()
        if r is not True:
            self.stop()
            return str(r)
        return True

    def set_mode(self, mode):
        if self._m is not None:
            self._m.setMode(mode)

    def set_target(self, midi):
        if self._m is not None:
            self._m.setTarget(midi or 0)

    def reset_range(self):
        if self._m is not None:
            self._m.resetRange()

    def stop(self):
        if self._m is not None:
            try:
                self._m.destroy()
            except Exception:
                pass
            self._m = None
        pp.stop_mic()

    @handle("", "hide")
    def form_hide(self, **event_args):
        self.stop()
