import json

from anvil import *
from anvil.js import window

from ._anvil_designer import TeachOneTemplate
from ... import homework, router, state


class TeachOne(TeachOneTemplate):
    """#teach/<id>: one homework for the teacher who made it: code, the class's problem notes, every student's attempts."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.hid = args[0] if args else ""
        self.students_panel.add_event_handler("x-changed", self._changed)
        state.set_control_attr(self.link_box, "readonly", "readonly")
        self.class_box.visible = self.no_students.visible = False
        self._load()

    def _changed(self, **event_args):
        self._load()

    def _load(self):
        r = state.call("studio_homework", self.hid)
        if not r:
            self.title_label.text = "This homework isn't here"
            self.info_label.text = "It was deleted, or it belongs to another teacher."
            self.all_box.visible = False
            return
        h = self._h = r["homework"]
        self.title_label.text = h["title"]
        self.info_label.text = "%s, %s%s%s" % (h["what"], state.plural(h["tries"] or 1, "time"), ", until " + state.short_date(h["due"]) if h["due"] else "",
                                               ". Closed: nobody can add attempts." if h["closed"] else "")
        self.code_label.text = h["code"]
        self.link_box.text = router.full("homework", h["code"])
        kids = h["students"]
        for k in kids:
            k["want"] = h["tries"] or 1
        self.students_panel.items = kids
        self.students_title.text = "%d of %d places taken" % (len(kids), h["places"]) if kids else "Students"
        self.no_students.visible = not kids
        self.close_button.text = "Open it again" if h["closed"] else "Close this homework"
        by = {}
        for k in kids:
            for n in k["notes"]:
                b = by.setdefault(n["m"], {"m": n["m"], "n": 0, "good": 0, "kind": ""})
                b["n"] += n["n"]
                b["good"] += n["good"]
                b["kind"] = b["kind"] or n["kind"]
        notes = [by[m] for m in sorted(by)]
        self.class_box.visible = bool(notes)
        if notes:
            lines = homework.note_lines(notes)
            self.class_keys.content = str(window.PP.art.keys(json.dumps(notes)))
            self.class_keys.label = "Piano with the class's notes"
            self.class_label.text = "\n".join(lines) if lines else "No weak spots: every note landed at least 8 times in 10."

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        if window.PPN.copy(self.link_box.text) is True:
            self.copy_button.text = "Copied"
        else:
            state.control(self.link_box).select()
            state.toast("Copy the marked link.")

    @handle("try_button", "click")
    def try_button_click(self, **event_args):
        router.go("play", "try:" + self.hid)

    @handle("close_button", "click")
    def close_button_click(self, **event_args):
        if state.call("studio_close", self.hid, not self._h["closed"]):
            self._load()

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("Every student's attempts and clips go with it.", title="Delete this homework?", buttons=[("Cancel", False), ("Delete", True)], role="app-dialog"):
            if state.call("studio_delete", self.hid):
                state.toast("Deleted", "ok")
                router.go("teach")
