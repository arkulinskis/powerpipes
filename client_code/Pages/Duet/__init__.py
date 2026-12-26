from anvil import *
import anvil.js
import anvil.media
import anvil.server
from anvil.js import window

from ._anvil_designer import DuetTemplate
from ... import game, pp, router, state

PART = {"tune": "the tune", "second": "the second voice"}


class Duet(DuetTemplate):
    """#duet (make one, your duets), #duet/new (check your recording, then make the link) and #duet/<key> (the link: hear the
    first part, sing the other, or play the finished duet). The sound leaves this device only with "Make the link" and
    "Send my part"."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.key = args[0] if args else ""
        self._d: dict = {}
        self._run: dict = {}   # what is playing: player, button, its label
        self._job: dict = {}
        self._parts: list = [None, None]
        self._tune, self._seconds, self._ready = [], 0, False
        for box in (self.make_box, self.join_box, self.mix_box, self.share_box, self.manage_row, self.mine_box):
            box.visible = False
        self.song_dd.items = [(s["title"] + (" (two voices)" if s["harmony"] else " (together)"), s["key"]) for s in game.content()["songs"]]
        self.song_dd.selected_value = "twinkle"
        self._sliders = [self.dom_nodes["late1"], self.dom_nodes["late2"]]
        for el in self._sliders:
            el.addEventListener("input", anvil.js.report_exceptions(self._nudged))
        state.set_control_attr(self.link_box, "readonly", "readonly")
        self._song_changed()

    @handle("", "show")
    def form_show(self, **event_args):
        if self._ready:
            return
        self._ready = True
        if not self.key:
            self._start_page()
        elif self.key == "new":
            j = game.any_job()
            if j.get("rec") and not j.get("duet"):
                self._review(j)
            else:
                router.go("duet")
        else:
            self._open()

    def leave(self):
        self._stop()

    # --------------------------------------------------------------- making one
    def _start_page(self):
        self.lead_label.text = "Record one part of a song and send a friend the link. They sing the other part over yours."
        self.make_box.visible = True
        me = state.me()
        if me:
            self.name_box.text = (me.get("name") or "").split(" ")[0] if "@" not in (me.get("name") or "@") else ""
            rows = anvil.server.call("duet_mine")
            self.mine_panel.items = rows
            self.mine_box.visible = bool(rows)
        else:
            self.record_button.text = "Create a free account to start"

    @handle("song_dd", "change")
    def song_dd_change(self, **event_args):
        self._song_changed()

    def _song_changed(self):
        two = (game.song(self.song_dd.selected_value) or {}).get("harmony")
        self.part_dd.items = [("The tune", "tune"), ("The second voice", "second")] if two else [("The tune, and so does your friend", "tune")]
        self.part_dd.selected_value = "tune"

    @handle("record_button", "click")
    def record_button_click(self, **event_args):
        if not state.me():   # the maker can delete the duet later, so it needs an owner. The friend needs no account.
            router.remember_after("#duet")
            router.go("auth", "signup")
            return
        name = (self.name_box.text or "").strip()
        if not name or "@" in name:
            state.toast("Type a first name or nickname for your friend to see.", "error")
            return
        song, part = self.song_dd.selected_value, self.part_dd.selected_value
        key = "duo:%s:%s" % (song, part)
        game.set_job(key, record=True, song=song, part=part, name=name)
        router.go("play", key)

    def _review(self, j):
        """My fresh recording: listen, nudge, then make the link (or send my answer)."""
        self._job = j
        rec, lv = j["rec"], j["level"]
        self._tune, self._seconds = game.duo_tune(lv, rec.lead)
        mine = {"buffer": window.PP.wav.buffer(rec.blob), "late": int(rec.late), "name": j["name"]}
        self.mix_box.visible = True
        self.send_box.visible = True
        if j.get("duet"):
            self._parts = [{"buffer": j["backing"]["buffer"], "late": j["backing"]["late"], "name": j["first"]}, mine]
            self.organ_box.visible = False
            self.mix_title.text = "How do you sound together?"
            self.mix_text.text = "Every microphone is a little late. Move your slider until the two voices start together."
            self.send_button.text = "Send my part"
            self.send_text.text = "%s, and anyone else with the link, can hear your part until the duet ends. You can delete it from this browser." % j["first"]
        else:
            self._parts = [mine, None]
            self.organ_box.checked = True
            self.title_label.text = lv["title"]
            self.lead_label.text = "Only on this device so far."
            self.mix_title.text = "Does it sit on the beat?"
            self.mix_text.text = "Every microphone is a little late. We guessed yours: move the slider until you and the organ start together."
            self.send_text.text = "Making the link uploads this recording. Anyone with the link can hear it for 14 days, then it is deleted. You can delete it sooner."
        self._show_sliders()

    @handle("send_button", "click")
    def send_button_click(self, **event_args):
        self._stop()
        j, rec = self._job, self._job["rec"]
        media = anvil.js.to_media(rec.blob)
        if j.get("duet"):
            r = state.call("duet_answer", j["duet"], {"name": j["name"], "late": self._late(1)}, media)
            if r:
                keys = pp.store_get("duets") or {}
                keys[j["duet"]] = r["token"]
                pp.store_set("duets", keys)
        else:
            r = state.call("duet_create", {"song": j["song"], "part": j["part"], "do": j["level"]["do"], "name": j["name"],
                                           "late": self._late(0), "lead": rec.lead}, media)
        if r:
            pp.jingle("star")
            game.set_job("")
            router.go("duet", j.get("duet") or r["key"])

    @handle("redo_button", "click")
    def redo_button_click(self, **event_args):
        j = self._job
        j.pop("rec", None)
        router.go("play", j["key"])

    # --------------------------------------------------------------- the link
    def _open(self):
        r = anvil.server.call("duet_open", self.key)
        if not r.get("ok"):
            self.title_label.text = "This duet is over"
            self.lead_label.text = r["error"] + " Duets delete themselves after 14 days."
            return
        d = self._d = r["duet"]
        both = d["answered"]
        self.title_label.text = d["title"]
        ends = "This duet deletes itself on %s." % state.short_date(d["expires"])
        j = game.any_job()
        if j.get("rec") and j.get("duet") == self.key and not both:
            self.lead_label.text = "%s sang %s. You sang %s." % (d["name"], PART[d["part"]], PART[d["other"]])
            self._review(j)
            return
        first = self._part(1, d["name"], d["late"])
        if both:
            self.lead_label.text = "%s sang %s, %s sang %s." % (d["name"], PART[d["part"]], d["name2"], PART[d["other"]])
            self._parts = [first, self._part(2, d["name2"], d["late2"])]
            self.mix_box.visible = True
            self.send_box.visible = False
            self.organ_box.visible = False
            self.mix_title.text = "Your duet"
            self.mix_text.text = "Not quite together? Move a slider and play it again. " + ends
            self._show_sliders()
        elif d["mine"]:
            self.lead_label.text = "You sang %s. Your friend sings %s." % (PART[d["part"]], PART[d["other"]])
            self._parts = [first, None]
            self.mix_box.visible = True
            self.send_box.visible = False
            self.organ_box.checked = True
            self.mix_title.text = "Your part"
            self._show_sliders()
        else:
            self.lead_label.text = "%s sang %s and saved %s for you." % (d["name"], PART[d["part"]], PART[d["other"]])
            self._parts = [first, None]
            self.hear_first.text = "Hear %s's part" % d["name"]
            self.join_button.text = "Sing " + PART[d["other"]]
            self.join_box.visible = True
        self._song_length(d)
        self.share_box.visible = d["mine"] and not both
        self.link_box.text = router.full("duet", self.key)
        self.ends_label.text = "Only people with this link can hear it. " + ends
        token = (pp.store_get("duets") or {}).get(self.key)
        self.manage_row.visible = d["mine"] or bool(token and both)
        self.delete_button.visible = d["mine"]
        self.take_back_button.visible = both
        self.take_back_button.text = "Delete the second part" if d["mine"] else "Delete my part"

    def _song_length(self, d):
        lv = game.level("duo:%s:%s" % (d["song"], d["part"]))
        lv["do"] = d["do"]
        self._tune, self._seconds = game.duo_tune(lv, d["lead"])

    def _part(self, which, name, late):
        media = anvil.server.call("duet_audio", self.key, which)
        if media is None:
            return None
        with anvil.media.TempUrl(media) as url:
            blob = window.PP.wav.load(url)
        return {"buffer": window.PP.wav.buffer(blob), "late": late, "name": name}

    @handle("hear_first", "click")
    def hear_first_click(self, **event_args):
        self._toggle(self.hear_first, "Hear %s's part" % self._d["name"])

    @handle("join_button", "click")
    def join_button_click(self, **event_args):
        name = (self.join_name.text or "").strip()
        if not name or "@" in name:
            state.toast("Type a first name or nickname first.", "error")
            return
        self._stop()
        d, first = self._d, self._parts[0]
        key = "duo:%s:%s" % (d["song"], d["other"])
        game.set_job(key, record=True, duet=self.key, name=name, first=d["name"], do=d["do"],
                     backing={"buffer": first["buffer"], "late": d["late"], "lead": d["lead"]})
        router.go("play", key)

    # --------------------------------------------------------------- the two sliders, play, save
    def _late(self, i):
        return int(float(self._sliders[i].value))

    def _show_sliders(self):
        for i, (box, label) in enumerate(((self.slide1, self.name1), (self.slide2, self.name2))):
            p = self._parts[i]
            box.visible = p is not None
            if p:
                label.text = "%s: start earlier or later" % p["name"]
                self._sliders[i].value = p["late"]
        if self._job.get("duet"):
            self.slide1.visible = False
        self._nudged(None)

    def _nudged(self, event):
        for i, label in enumerate((self.late1_label, self.late2_label)):
            v = self._late(i)
            label.text = "%.2f s earlier" % (v / 1000.0) if v > 0 else "%.2f s later" % (-v / 1000.0) if v < 0 else "as recorded"
            if self._parts[i]:
                self._parts[i]["late"] = v

    def _js_parts(self):
        out = window.Array()
        for p in self._parts:
            if p:
                o = pp.js({"late": p["late"], "gain": 1})
                o.buffer = p["buffer"]
                out.push(o)
        return out

    def _toggle(self, button, label):
        if self._run:
            self._stop()
            return
        organ = pp.js(self._tune) if self.organ_box.checked and self.mix_box.visible and self.organ_box.visible else None
        player = window.PP.duet.play(self._js_parts(), organ, self._seconds, anvil.js.report_exceptions(self._stop))
        self._run = {"player": player, "button": button, "label": label}
        button.text = "Stop"

    def _stop(self, *args):
        run, self._run = self._run, {}
        if run:
            run["player"].stop()
            run["button"].text = run["label"]

    @handle("play_button", "click")
    def play_button_click(self, **event_args):
        self._toggle(self.play_button, "Play")

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        blob = window.PP.duet.mix(self._js_parts(), self._seconds)
        window.PP.wav.save(blob, "powerpipes duet.wav")

    # --------------------------------------------------------------- share and delete
    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        if window.PPN.copy(self.link_box.text) is True:
            self.copy_button.text = "Copied"
        else:
            state.control(self.link_box).select()
            state.toast("Copy the marked link.")

    @handle("take_back_button", "click")
    def take_back_button_click(self, **event_args):
        if confirm("The recording is deleted for everyone.", title="Delete the second part?", buttons=[("Cancel", False), ("Delete", True)], role="app-dialog"):
            keys = pp.store_get("duets") or {}
            if state.call("duet_take_back", self.key, keys.pop(self.key, None)):
                pp.store_set("duets", keys)
                router.show()

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("Both parts are deleted and the link stops working.", title="Delete this duet?", buttons=[("Cancel", False), ("Delete", True)], role="app-dialog"):
            if state.call("duet_delete", self.key):
                state.toast("Deleted", "ok")
                router.go("duet")
