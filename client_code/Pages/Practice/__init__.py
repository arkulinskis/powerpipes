from anvil import *

from ._anvil_designer import PracticeTemplate
from ... import game, pp, router, rules, state

MODES = {
    "tuner": ("Pitch mirror", "Pick a note, press Hear it, then sing it. Pip glows gold when you're right on it, and "
              "the line shows if you're a little high or low."),
    "range": ("Find my range", "Two minutes, one note at a time. Pip starts on any note you like, then leads you down and up. "
              "Stop when it stops being easy: comfortable is what counts, not the last squeak."),
    "slides": ("See the slide", ""),
    "breath": ("Breath meter", "Breathe in low, into your belly, then hold one soft \"sss\" or \"ooh\" for as long as "
               "it stays steady. Ten seconds earns the Big lungs badge."),
}


class Practice(PracticeTemplate):
    """#practice/<mode>: the pitch mirror (tuner), the guided range check, slides against clean jumps, the breath meter."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.mode = args[0] if args and args[0] in MODES else "tuner"
        s = game.singer()
        self.target = int(((s.get("low") or 55) + (s.get("high") or 74)) / 2)
        self.low, self.high = None, None
        self.best_breath = float(s.get("breath") or 0)
        for name, el in (("tuner", self.tab_tuner), ("range", self.tab_range), ("slides", self.tab_slides), ("breath", self.tab_breath)):
            el.classes["on"] = name == self.mode
        self.mode_title.text = MODES[self.mode][0]
        self.mode_text.text = MODES[self.mode][1]
        self.tuner_part.visible = self.mode == "tuner"
        self.range_part.visible = self.mode == "range"
        self.breath_part.visible = self.mode == "breath"
        self.slides_page.visible = self.mode == "slides"
        self.live_page.visible = self.mode != "slides"
        self.range_host.visible = self.mode == "range"
        self.mirror.visible = self.mode != "range"
        self.check_row.visible = False
        self.off_text.text = "Pip plays a note, you sing it back." if self.mode == "range" else "Turn on the microphone and sing. Pip follows your voice."
        if self.mode == "range":
            self.start_button.text = "Start the two-minute check"
        state.live(self.mode_text)
        if self.mode == "slides":
            self.jump_dd.items = [("%s (%s)" % (i[1], i[2]), i[0]) for i in game.INTERVALS]
            self.jump_dd.selected_value = 7
            self._last = game.last_line()
            self.last_title.text = "Your last line: " + self._last["title"] if self._last else "Your line"
            self.last_none.visible = not self._last
        self._show_target()
        self._show_range(s.get("low"), s.get("high"), True)
        self.breath_last.text = "Hold one note"
        self._show_breath()

    def leave(self):
        self.mirror.stop()
        self.check.stop()

    @handle("", "show")
    def form_show(self, **event_args):
        if self.mode == "slides" and self._last:
            self.last_view.show(self._last["lines"], self._last["do"], game.settings())

    @handle("clean_button", "click")
    def clean_button_click(self, **event_args):
        router.go("play", "slide:%d:step" % self.jump_dd.selected_value)

    @handle("glide_button", "click")
    def glide_button_click(self, **event_args):
        router.go("play", "slide:%d:glide" % self.jump_dd.selected_value)

    # --------------------------------------------------------------- microphone
    @handle("start_button", "click")
    def start_button_click(self, **event_args):
        if self.mode == "range":
            r = self.check.start(game.singer().get("outfit") or "scarf", game.settings().get("quiet"))
            if r is True:
                self.off_box.visible = False
                self.mic_error.visible = False
                self.check_row.visible = True
                self.enough_button.visible = False
            else:
                self.mic_error.text = r
                self.mic_error.visible = True
            return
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
            self.voice_label.text = ("Saved. " if saved else "") + "%d notes. Closest voice type: %s. Types are a rough guide, not a test." % (
                high - low + 1, v["name"])
        else:
            self.range_label.text = "Not measured yet"
            self.voice_label.text = "Until then, songs sit in a middle range."
        self.range_art.label = self.range_label.text
        self.save_range_button.visible = bool(low and high and not saved and high - low >= 3)
        self.reset_range_button.visible = bool(self.low)
        self.keys_box.visible = bool(low and high and saved)
        if low and high and saved:
            out = []
            for sg in game.content()["songs"]:
                do = rules.do_for(sg["lo"], sg["hi"], low, high)
                out.append("%s: %s to %s" % (sg["title"], pp.letter(do + sg["lo"]), pp.letter(do + sg["hi"])))
            self.keys_label.text = "\n".join(out)

    @handle("check", "stage")
    def check_stage(self, name, text, **event_args):
        self.mode_text.text = text
        self.enough_button.visible = name in ("down", "up")
        self.enough_button.text = "That's low enough" if name == "down" else "That's high enough"

    @handle("check", "range")
    def check_range(self, low, high, **event_args):
        self.range_label.text = "%s to %s so far" % (pp.letter(low), pp.letter(high))

    @handle("check", "done")
    def check_done(self, low, high, seconds, **event_args):
        self.check_row.visible = False
        self.check.stop()
        if high - low < 3:
            self.mode_text.text = "That was only a note or two. Try again closer to the microphone, or in a quieter room."
            self.reset_range_button.visible = True
            return
        self.low, self.high = low, high
        pp.jingle("star")
        self.mode_text.text = "Done in %d seconds. Happy with it?" % seconds
        self._show_range(low, high)

    @handle("enough_button", "click")
    def enough_button_click(self, **event_args):
        self.check.enough()

    @handle("again_button", "click")
    def again_button_click(self, **event_args):
        self.check.again()

    @handle("save_range_button", "click")
    def save_range_button_click(self, **event_args):
        if self.low and self.high and game.save_singer({"low": self.low, "high": self.high}):
            pp.jingle("star")
            state.toast("Range saved. Every song and stop now fits your voice.", "ok")
            self._show_range(self.low, self.high, True)

    @handle("reset_range_button", "click")
    def reset_range_button_click(self, **event_args):
        self.low, self.high = None, None
        self._show_range(None, None)
        self.off_box.visible = True
        self.mode_text.text = MODES["range"][1]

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
