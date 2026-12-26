from anvil import *
from anvil.js import window

from ._anvil_designer import PlayTemplate
from ...Dialogs.LineResult import LineResult
from ...Dialogs.Results import Results
from ...Dialogs.VoicePick import VoicePick
from ... import game, homework, pp, router, state

BACK = {"song": ("songs",), "harm": ("songs",), "slide": ("practice", "slides"), "mel": ("teach",), "duo": ("duet",)}
WHY = {"top": ("The high notes keep missing", "Several notes near the top of your range didn't land. A tired voice does that, and so do songs that sit too high: Find my range can lower them."),
       "jumps": ("Your pitch keeps jumping", "It jumped away and back several times while you held a note. A tired voice can do that."),
       "time": ("Time for a break?", "You have been singing for a good while without one.")}


class Play(PlayTemplate):
    """#play/<key>: one level on the stage (see game.level for the keys). The engine plays, listens and scores; this page
    shows the step, the lessons, microphone problems, a rest suggestion and the results, and stores the result. Practice
    (slides, homework, a teacher's song, duet parts) never touches stars or streaks. Recording only happens when a page
    set game.set_job(key, record=True) after a click, and the red badge shows while it is on."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.key = args[0] if args else ""
        self.kind = self.key.split(":")[0]
        self.job = game.job(self.key)
        self._started = False
        self._here = True
        self._dialog: list = []
        self._lv: dict = {}
        self._quit_text()
        for box in (self.lesson_box, self.mic_box, self.rest_box, self.rec_badge):
            box.visible = False
        self.skip_button.visible = self.key == "warmup"   # in the game a skipped step would leave only the easy ones to score
        state.live(self.phase_label)

    def _quit_text(self):
        self.quit_button.text = {"song": "Songbook", "harm": "Songbook", "slide": "Practice", "hw": "Homework", "try": "Studio",
                                 "mel": "Studio", "duo": "Duet"}.get(self.kind, "Map")

    def leave(self):
        self._here = False
        self.stage.destroy()
        for d in self._dialog:   # the Back button with the results open: close them, the page is gone
            d.raise_event("x-close-alert", value=None)

    def _ask(self, form):
        self._dialog = [form]
        choice = alert(form, buttons=[], role="app-dialog", dismissible=False, large=True)
        self._dialog = []
        return choice

    def _back(self):
        if self.kind == "hw":
            router.go("homework", self.key[3:])
        elif self.kind == "try":
            router.go("teach", self.key[4:])
        elif self.kind == "duo" and self.job.get("duet"):
            router.go("duet", self.job["duet"])
        else:
            router.go(*BACK.get(self.kind, ("tour",)))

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
            state.toast("We couldn't find that one.", "error")
            self._back()
            return
        self._lv = lv
        self.title_label.text = lv["title"]
        self._start()

    def _start(self):
        self.mic_box.visible = False
        self.lesson_box.visible = False
        self.rest_box.visible = False
        self.pause_button.text = "Pause"
        self.tip_label.text = ""
        record = bool(self.job.get("record"))
        self.rec_badge.visible = record
        self.rec_label.text = "Recording, because you asked for it. It stays in this browser."
        st = dict(game.settings())
        if self._lv.get("exact"):
            st["fold"] = False
        self.stage.start(self._lv, st, game.singer().get("outfit") or "scarf", record, self.job.get("backing"))

    @handle("stage", "step")
    def stage_step(self, index, count, kind, title, text="", left=0, **event_args):
        line = "Step %d of %d · %s" % (index + 1, count, title) if count > 1 else title
        if self.key == "warmup":
            line += " · about %d min left" % max(1, int(round(left / 60.0)))
        self.step_label.text = line
        self.tip_label.text = text if kind != "lesson" else ""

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

    @handle("skip_button", "click")
    def skip_button_click(self, **event_args):
        self.stage.skip_step()

    # --------------------------------------------------------------- microphone
    @handle("stage", "mic_problem")
    def stage_mic_problem(self, message, **event_args):
        self.mic_text.text = message
        self.mic_box.visible = True

    @handle("stage", "leak")
    def stage_leak(self, **event_args):
        state.toast("Pip hears the organ through your microphone, so the organ stays quiet while you sing. Headphones bring it back.")

    @handle("stage", "no_recording")
    def stage_no_recording(self, **event_args):
        self.rec_badge.visible = False
        state.toast("This browser couldn't record, so you're only singing this time.", "error")

    @handle("mic_retry_button", "click")
    def mic_retry_button_click(self, **event_args):
        self._start()

    @handle("mic_map_button", "click")
    def mic_map_button_click(self, **event_args):
        self._back()

    # --------------------------------------------------------------- pause, stop, rest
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
        self._back()

    @handle("stage", "rest")
    def stage_rest(self, reason, minutes, **event_args):
        self.rest_title.text, text = WHY.get(reason, WHY["time"])
        self.rest_text.text = text + (" You've sung for about %s." % state.plural(minutes, "minute") if minutes else "")
        self.rest_box.visible = True
        state.focus(self.rest_stop_button)

    @handle("rest_go_button", "click")
    def rest_go_button_click(self, **event_args):
        window.PP.rest.later()
        self.rest_box.visible = False
        self.stage.go_on()

    @handle("rest_stop_button", "click")
    def rest_stop_button_click(self, **event_args):
        seconds = self.stage.so_far()["seconds"]
        window.PP.rest.done()
        self.stage.destroy()
        if game.rest_stop(seconds):
            state.toast("Good call. Today counts, tomorrow is covered, and Pip waits here.", "ok")
        self._back()

    # --------------------------------------------------------------- the end
    @handle("stage", "done")
    def stage_done(self, result, **event_args):
        game.remember_line(self._lv, result)
        rec = self.stage.recording(60 if self.kind == "hw" else 76) if self.job.get("record") else None
        self.rec_badge.visible = False
        if self.kind == "duo":
            self._duo_done(rec, result)
        elif game.is_practice(self.key):
            self._practice_done(rec, result)
        else:
            self._game_done(rec, result)

    def _duo_done(self, rec, result):
        if rec is None:
            state.toast("Nothing was recorded. Start again from the duet page.", "error")
        else:
            self.job["rec"] = rec
            self.job["score"] = result.get("score") or 0
            self.job["level"] = self._lv
        router.go("duet", self.job.get("duet") or "new")

    def _practice_done(self, rec, result):
        st, pct = game.settings(), int(round(100 * (result.get("score") or 0)))
        ways = [("Again", "again"), ("Done", "back")]
        text = "%d%% of the notes. This was practice: no stars, nothing stored." % pct
        code = None
        if self.kind == "slide":
            glide = self.key.endswith("glide")
            ways = [("Again", "again"), ("Now sing it clean" if glide else "Now glide it", "swap"), ("Done", "back")]
            text = "Compare it with the clean jump: the blue part is the slide." if glide else \
                "A clean jump goes gold at once. Blue at the start of a note means you slid up or down into it."
        elif self.kind == "hw":
            code = self.key[3:]
            sent = homework.send(code, result, st)
            text = "%d%% of the notes. This attempt was not sent." % pct
            if sent:
                text = "%d%% of the notes. Attempt %d is with your teacher: the score and the notes, no sound." % (pct, sent["tries"])
        choice = self._ask(LineResult(self._lv, result, text, ways, rec if code else None, code))
        if not self._here:
            return
        if choice == "again":
            self._start()
        elif choice == "swap":
            router.go("play", self.key.rsplit(":", 1)[0] + (":step" if self.key.endswith("glide") else ":glide"))
        else:
            self._back()

    def _game_done(self, rec, result):
        r = game.finish(self.key, result)
        if r is None:
            router.go("tour")
            return
        if rec is not None:
            self._keep(rec, r)
        choice = self._ask(Results(r, self._lv, result.get("lines")))
        if not self._here:
            return
        if choice == "again":
            self._start()
        elif choice == "record":
            self.job = game.set_job(self.key, record=True)
            self._start()
        elif choice == "next":
            router.go("play", game.next_stop())
        elif choice == "songs":
            router.go("songs")
        elif choice == "then":
            router.go("then")
        else:
            router.go("tour")

    def _keep(self, rec, r):
        """The recording the singer asked for goes into this browser's own storage, nowhere else."""
        try:
            window.PP.takes.add(pp.js({"song": self.key, "title": self._lv["title"], "day": pp.today(), "score": r["score"]}), rec.take)
            window.PP.takes.persist()
        except Exception as e:
            print("recording not kept: %r" % (e,))
            state.toast("This browser didn't keep the recording. Private windows and full disks do that.", "error")
            return
        self.job = {}
        state.toast("Recording kept in this browser. Find it under Then and now.", "ok")
