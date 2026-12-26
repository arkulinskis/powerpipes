from anvil import *

from ._anvil_designer import HomeworkTemplate
from ... import game, homework, pp, router, state


class Homework(HomeworkTemplate):
    """#homework (type the code) and #homework/<code>: what is asked, what the teacher will see, join with a nickname, sing,
    and the student's own row exactly as the teacher gets it. No account."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.code = homework.code_of(args[0]) if args else ""
        self.sheet.visible = False
        self.code_box.visible = not self.code
        self.known_panel.items = homework.codes()
        state.set_control_attr(self.code_input, "autocomplete", "off")
        state.set_control_attr(self.code_input, "autocapitalize", "characters")
        if self.code:
            self._load()

    def _load(self):
        m = homework.mine(self.code)
        if m:
            self._show(m["homework"], m["mine"])
            return
        r = homework.peek(self.code)
        if not r.get("ok"):
            state.toast(r["error"], "error")
            self.code_box.visible = True
            self.code_input.text = self.code
            return
        self._show(r["homework"], None)

    def _show(self, h, mine):
        self._h = h
        self.sheet.visible = True
        self.title_label.text = h["title"]
        self.from_label.text = "From %s" % h["teacher"]
        self.what_label.text = h["what"]
        self.tries_label.text = state.plural(h["tries"] or 1, "time")
        self.due_label.text = state.short_date(h["due"]) if h["due"] else "No date"
        self.note_label.text = h["note"]
        self.note_label.visible = bool(h["note"])
        self.join_box.visible = mine is None and not h["closed"]
        self.mine_box.visible = mine is not None
        if h["closed"]:
            self.from_label.text += " · closed, so new attempts don't count"
        if mine is None:
            return
        self.sing_button.visible = self.record_check.visible = not h["closed"]
        n, want = mine["tries"], h["tries"] or 1
        self.progress_label.text = "%s, you're in. Your first attempt is waiting." % mine["name"] if not n else \
            "%d of %d sung, %s." % (n, want, mine["name"]) if n < want else "All %d sung, %s. Every extra one counts too." % (want, mine["name"])
        self.attempts.show(mine)
        self.clip_box.visible = mine["clip"]
        if mine["clip"]:
            self.clip_label.text = "Your teacher can listen to the clip you sent on %s. It is deleted after 60 days." % state.short_date(mine["clip_at"])

    @handle("code_input", "pressed_enter")
    def code_input_pressed_enter(self, **event_args):
        self.open_button_click()

    @handle("open_button", "click")
    def open_button_click(self, **event_args):
        code = homework.code_of(self.code_input.text)
        if len(code) != 8:
            state.toast("The code has eight letters and numbers.", "error")
            return
        router.go("homework", code)

    @handle("nick_input", "pressed_enter")
    def nick_input_pressed_enter(self, **event_args):
        self.join_button_click()

    @handle("join_button", "click")
    def join_button_click(self, **event_args):
        if homework.join(self.code, self.nick_input.text):
            pp.jingle("star")
            router.show()

    @handle("sing_button", "click")
    def sing_button_click(self, **event_args):
        key = "hw:" + self.code
        game.set_job(key, record=bool(self.record_check.checked))
        router.go("play", key)

    @handle("clip_delete", "click")
    def clip_delete_click(self, **event_args):
        if homework.delete_clip(self.code):
            state.toast("Deleted. Your teacher can't play it any more.", "ok")
            router.show()

    @handle("leave_button", "click")
    def leave_button_click(self, **event_args):
        if confirm("Your name, attempts and clip are deleted. Your teacher no longer sees you here.", title="Leave this homework?",
                   buttons=[("Stay", False), ("Leave", True)], role="app-dialog"):
            if homework.leave(self.code):
                state.toast("You've left, and everything you sent is deleted.", "ok")
                router.go("tour")
