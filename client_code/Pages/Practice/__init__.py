from anvil import *

from ._anvil_designer import PracticeTemplate
from ... import game, pp, router, rules, state

MODES = {
    "tuner": ("Pitch mirror", "Pick a note, press Hear it, then sing it. Pip glows gold when you're right on it, and "
              "the line shows if you're a little high or low."),
    "range": ("Find your range", "Sing your lowest comfortable \"ooh\", then slide up to your highest easy note. "
              "No straining: comfortable is what counts. Then save it, and every level fits your voice."),
    "breath": ("Breath meter", "Breathe in low, into your belly, then hold one soft \"sss\" or \"ooh\" for as long as "
               "it stays steady. Ten seconds earns the Big lungs badge."),
}


class Practice(PracticeTemplate):
    """#practice/<mode>: the pitch mirror (tuner), range finder and breath meter."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.mode = args[0] if args and args[0] in MODES else "tuner"
        s = game.singer()
        self.target = int(((s.get("low") or 55) + (s.get("high") or 74)) / 2)
        self.low, self.high = None, None
        self.best_breath = float(s.get("breath") or 0)
        for name, el in (("tuner", self.tab_tuner), ("range", self.tab_range), ("breath", self.tab_breath)):
            el.classes["on"] = name == self.mode
        self.mode_title.text = MODES[self.mode][0]
        self.mode_text.text = MODES[self.mode][1]
        self.tuner_part.visible = self.mode == "tuner"
        self.range_part.visible = self.mode == "range"
        self.breath_part.visible = self.mode == "breath"
        self.off_text.text = "Turn on the microphone and sing. Pip follows your voice."
        self._show_target()
        self._show_range(s.get("low"), s.get("high"), True)
        self.breath_last.text = "Hold one note"
        self._show_breath()

    def leave(self):
        self.mirror.stop()

    # --------------------------------------------------------------- microphone
    @handle("start_button", "click")
    def start_button_click(self, **event_args):
        r = self.mirror.start(self.mode, game.singer().get("outfit") or "scarf",
                              self.target if self.mode == "tuner" else 0)
        if r is True:
            self.off_box.visible = False
            self.mic_error.visible = False
        else:
            self.mic_error.text = r
            self.mic_error.visible = True

    @handle("warm_button", "click")
    def warm_button_click(self, **event_args):
        router.go("play", "warmup")

    # --------------------------------------------------------------- tuner
    def _show_target(self):
        self.target_label.text = "Target: %s" % pp.letter(self.target)

    def _move(self, d):
        self.target = max(36, min(84, self.target + d))
        self._show_target()
        self.mirror.set_target(self.target)
        pp.play(self.target, 0.9)

    @handle("down_button", "click")
    def down_button_click(self, **event_args):
        self._move(-1)

    @handle("up_button", "click")
    def up_button_click(self, **event_args):
        self._move(1)

    @handle("hear_button", "click")
    def hear_button_click(self, **event_args):
        pp.play(self.target, 1.4)

    # --------------------------------------------------------------- range
    def _show_range(self, low, high, saved=False):
        v = rules.voice_type(low, high)
        self.range_art.content = pp.art_range(low, high, v["key"] if v else None)
        if low and high and v:
            self.range_label.text = "%s to %s" % (pp.letter(low), pp.letter(high))
            self.voice_label.text = ("Saved. " if saved else "") + "Closest voice type: %s (%d notes)" % (
                v["name"], high - low + 1)
        else:
            self.range_label.text = "Not measured yet"
            self.voice_label.text = "Turn on the microphone, sing low, then high."
        self.range_art.label = self.range_label.text

    @handle("mirror", "range")
    def mirror_range(self, low, high, **event_args):
        self.low, self.high = low, high
        self._show_range(low, high)
        self.save_range_button.enabled = high - low >= 3

    @handle("save_range_button", "click")
    def save_range_button_click(self, **event_args):
        if self.low and self.high and game.save_singer({"low": self.low, "high": self.high}):
            pp.jingle("star")
            state.toast("Range saved. Every level now fits your voice.", "ok")
            self._show_range(self.low, self.high, True)

    @handle("reset_range_button", "click")
    def reset_range_button_click(self, **event_args):
        self.low, self.high = None, None
        self.mirror.reset_range()
        self.save_range_button.enabled = False
        self._show_range(None, None)

    # --------------------------------------------------------------- breath
    def _show_breath(self):
        self.breath_best.text = ("Your best: %.1f seconds" % self.best_breath) if self.best_breath else "No long note yet"

    @handle("mirror", "breath")
    def mirror_breath(self, seconds, **event_args):
        self.breath_last.text = "%.1f seconds" % seconds
        if seconds > self.best_breath:
            self.best_breath = seconds
            self._show_breath()
            if seconds >= 10:
                pp.jingle("star")
