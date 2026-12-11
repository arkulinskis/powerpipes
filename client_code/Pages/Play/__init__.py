from anvil import *

from ._anvil_designer import PlayTemplate
from ...Dialogs.Results import Results
from ...Dialogs.VoicePick import VoicePick
from ... import game, pp, router, state


class Play(PlayTemplate):
    """#play/<key>: one level on the stage (a trip stop, "song:<key>" or "warmup"). The engine plays, listens and
    scores; this page shows the step, the lessons, microphone problems and the results, and stores the result."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.key = args[0] if args else ""
        self._started = False
        self._lv = None
        self.lesson_box.visible = False
        self.mic_box.visible = False
        state.live(self.phase_label)

    def leave(self):
        self.stage.destroy()

    @handle("", "show")
    def form_show(self, **event_args):
        if self._started:
            return
        self._started = True
        key = self.key
        if key in game.content()["levels"] and game.status(key) == "locked":
            state.toast("That stop is still ahead on the road.")
            router.go("tour")
            return
        if not game.has_range() and not pp.store_get("asked_voice"):
            pp.store_set("asked_voice", True)
            pick = alert(VoicePick(), buttons=[], role="app-dialog", dismissible=True)
            if pick == "measure":
                router.go("practice", "range")
                return
            if pick in ("low", "high", "kid"):
                game.save_singer({"voice_preset": pick})
        lv = game.level(key)
        if lv is None:
            state.toast("We couldn't find that song.", "error")
            router.go("tour")
            return
        self._lv = lv
        self.title_label.text = lv["title"]
        self._start()

    def _start(self):
        self.mic_box.visible = False
        self.lesson_box.visible = False
        self.pause_button.text = "Pause"
        self.stage.start(self._lv, game.settings(), game.singer().get("outfit") or "scarf")

    @handle("stage", "step")
    def stage_step(self, index, count, kind, title, **event_args):
        self.step_label.text = "Step %d of %d · %s" % (index + 1, count, title)

    @handle("stage", "phase")
    def stage_phase(self, phase, text, **event_args):
        self.phase_label.text = text

    @handle("stage", "lesson")
    def stage_lesson(self, title, text, art, **event_args):
        self.lesson_title.text = title
        self.lesson_text.text = text
        self.lesson_art.content = pp.art_pip(game.singer().get("outfit") or "scarf", "sing" if art == "listen" else "happy")
        self.lesson_box.visible = True
        state.focus(self.got_button)

    @handle("got_button", "click")
    def got_button_click(self, **event_args):
        self.lesson_box.visible = False
        self.stage.next()

    @handle("stage", "mic_problem")
    def stage_mic_problem(self, message, **event_args):
        self.mic_text.text = message
        self.mic_box.visible = True

    @handle("mic_retry_button", "click")
    def mic_retry_button_click(self, **event_args):
        self._start()

    @handle("mic_map_button", "click")
    def mic_map_button_click(self, **event_args):
        router.go("tour")

    @handle("pause_button", "click")
    def pause_button_click(self, **event_args):
        if self.stage.is_paused():
            self.stage.resume()
            self.pause_button.text = "Pause"
        else:
            self.stage.pause()
            self.pause_button.text = "Go on"

    @handle("quit_button", "click")
    def quit_button_click(self, **event_args):
        router.go("songs" if self.key.startswith("song:") else "tour")

    @handle("stage", "done")
    def stage_done(self, result, **event_args):
        r = game.finish(self.key, result)
        if r is None:
            router.go("tour")
            return
        choice = alert(Results(r, self._lv), buttons=[], role="app-dialog", dismissible=False)
        if choice == "again":
            self._start()
        elif choice == "next":
            router.go("play", game.next_stop())
        elif choice == "songs":
            router.go("songs")
        else:
            router.go("tour")
