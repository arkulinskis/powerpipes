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

    def start(self, level, settings, outfit="scarf", record=False, backing=None):
        """record: keep this singing in the page (recording() returns it; nothing is stored or sent here).
        backing: {"buffer", "late" (ms), "lead"} = a friend's part, played instead of the organ."""
        self.destroy()
        quiet = bool(settings.get("quiet"))
        opts = pp.js({"names": settings.get("names", "solfege"), "tol": settings.get("tol", 70),
                      "fold": settings.get("fold", True), "guide": min(settings.get("guide", 0.5), 0.25) if quiet else settings.get("guide", 0.5),
                      "latency": settings.get("latency", 0.12), "outfit": outfit or "scarf",
                      "quiet": quiet, "rest": settings.get("rest", True), "record": bool(record), "high": level.get("high") or 0})
        if backing:
            opts.backing = pp.js({"gain": 0.9, "lead": backing.get("lead") or 0, "shift": -(backing.get("late") or 0) / 1000.0})
            opts.backing.buffer = backing["buffer"]
        window.PP.audio.setVolume(0.35 if quiet else 0.8)
        opts.onStep = anvil.js.report_exceptions(self._step)
        opts.onPhase = anvil.js.report_exceptions(self._phase)
        opts.onLesson = anvil.js.report_exceptions(self._lesson)
        opts.onDone = anvil.js.report_exceptions(self._done)
        opts.onMic = anvil.js.report_exceptions(self._mic)
        opts.onRest = anvil.js.report_exceptions(self._rest)
        opts.onLeak = anvil.js.report_exceptions(self._leak)
        opts.onRec = anvil.js.report_exceptions(self._no_rec)
        self._stage = window.PP.Stage(self.dom_nodes["host"], pp.js(level), opts)
        self._stage.start()

    def _step(self, i, n, kind, title, text="", left=0, *rest):
        self.raise_event("step", index=int(i), count=int(n), kind=str(kind), title=str(title), text=str(text or ""), left=int(left or 0))

    def _rest(self, reason, minutes, *rest):
        self.raise_event("rest", reason=str(reason), minutes=int(minutes))

    def _leak(self, *rest):
        self.raise_event("leak")

    def _no_rec(self, *rest):
        self.raise_event("no_recording")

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

    def skip_step(self):
        """The singer skips a step: it isn't scored."""
        if self._stage is not None:
            self._stage.skipStep()

    def go_on(self):
        """After a rest suggestion."""
        if self._stage is not None:
            self._stage.goOn()

    def so_far(self):
        import json
        return json.loads(str(self._stage.soFar())) if self._stage is not None else {"seconds": 0, "steps": []}

    def recording(self, seconds=76):
        """What was recorded in this level (a JS object {blob, seconds, lead, late, take}), or None."""
        return self._stage.recording(seconds) if self._stage is not None else None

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
