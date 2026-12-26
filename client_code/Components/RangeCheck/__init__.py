import json

from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import RangeCheckTemplate
from ... import pp


class RangeCheck(RangeCheckTemplate):
    """The organ leads down, then up; you answer until it stops being easy."""

    def __init__(self, **properties):
        self._r = None
        super().__init__(**properties)

    def start(self, outfit="scarf", quiet=False):
        self.stop()
        opts = pp.js({"outfit": outfit or "scarf", "quiet": bool(quiet)})
        opts.onStage = anvil.js.report_exceptions(lambda n, t, *a: self.raise_event("stage", name=str(n), text=str(t)))
        opts.onRange = anvil.js.report_exceptions(lambda lo, hi, *a: self.raise_event("range", low=int(lo), high=int(hi)))
        opts.onDone = anvil.js.report_exceptions(self._done)
        self._r = window.PP.RangeCheck(self.dom_nodes["host"], opts)
        r = self._r.start()
        if r is not True:
            self.stop()
            return str(r)
        return True

    def _done(self, data, *args):
        d = json.loads(str(data))
        self.raise_event("done", low=d["low"], high=d["high"], seconds=d["seconds"])

    def enough(self):
        if self._r is not None:
            self._r.enough()

    def again(self):
        if self._r is not None:
            self._r.again()

    def stop(self):
        if self._r is not None:
            self._r.destroy()
            self._r = None
        pp.stop_mic()

    @handle("", "hide")
    def form_hide(self, **event_args):
        self.stop()
