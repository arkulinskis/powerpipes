from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import StageTemplate
from ... import pp


class Stage(StageTemplate):
    """A level on the singing stage (pp-stage.js PP.Stage). The engine draws and scores everything; this component
    turns its callbacks into Anvil events and stops it (and the microphone) when the page goes away."""

    def __init__(self, **properties):
        self._stage = None
        super().__init__(**properties)

    def start(self, level, settings, outfit="scarf"):
        self.destroy()
        opts = pp.js({"names": settings.get("names", "solfege"), "tol": settings.get("tol", 70),
                      "fold": settings.get("fold", True), "guide": settings.get("guide", 0.5),
                      "latency": settings.get("latency", 0.12), "outfit": outfit or "scarf"})
        opts.onStep = anvil.js.report_exceptions(self._step)
        opts.onPhase = anvil.js.report_exceptions(self._phase)
        opts.onLesson = anvil.js.report_exceptions(self._lesson)
        opts.onDone = anvil.js.report_exceptions(self._done)
        opts.onMic = anvil.js.report_exceptions(self._mic)
        self._stage = window.PP.Stage(self.dom_nodes["host"], pp.js(level), opts)
        self._stage.start()

    def _step(self, i, n, kind, title, *rest):
        self.raise_event("step", index=int(i), count=int(n), kind=str(kind), title=str(title))

    def _phase(self, phase, text, *rest):
        self.raise_event("phase", phase=str(phase), text=str(text or ""))

    def _lesson(self, title, text, art, *rest):
        self.raise_event("lesson", title=str(title), text=str(text), art=str(art or ""))

    def _done(self, result_json, *rest):
        import json
        self.raise_event("done", result=json.loads(str(result_json)))

    def _mic(self, message, *rest):
        self.raise_event("mic_problem", message=str(message))

    def next(self):
        if self._stage is not None:
            self._stage.next()

    def pause(self):
        if self._stage is not None:
            self._stage.pause()

    def resume(self):
        if self._stage is not None:
            self._stage.resume()

    def retry(self):
        if self._stage is not None:
            self._stage.retry()

    def skip(self):
        """Tests: finish the current step now."""
        if self._stage is not None:
            self._stage.skip()

    def is_paused(self):
        return bool(self._stage is not None and self._stage.isPaused())

    def destroy(self):
        if self._stage is not None:
            try:
                self._stage.destroy()
            except Exception:
                pass
            self._stage = None
        pp.stop_mic()

    @handle("", "hide")
    def form_hide(self, **event_args):
        self.destroy()
