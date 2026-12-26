import json

from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import MelodyTemplate
from ... import router, state


class Melody(MelodyTemplate):
    """#melody and #melody/<id>: a teacher's own song, from a file read in the browser (theme/assets/pp-import.js) or by hand."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.mid, self._notes, self._drawn = args[0] if args else None, [], False
        self.part_field.visible = False
        self.bpm_box.text = "90"
        self.rights_box.visible = not self.mid
        self.delete_button.visible = bool(self.mid)
        self.dom_nodes["file"].addEventListener("change", anvil.js.report_exceptions(self._file))
        state.live(self.file_note)
        if self.mid:
            r = state.call("melody_get", self.mid)
            if r:
                m = r["melody"]
                self.title_label.text = m["title"]
                self.name_box.text, self.bpm_box.text, self._notes = m["title"], str(m["bpm"]), m["notes"]

    @handle("", "show")
    def form_show(self, **event_args):
        if not self._drawn:
            self._drawn = True
            self.editor.load(self._notes, self._bpm())

    def leave(self):
        self.editor.clear()

    def _bpm(self):
        try:
            return max(40, min(200, int(float(self.bpm_box.text or 90))))
        except (TypeError, ValueError):
            return 90

    def _file(self, event):
        text = str(window.PP.tune.openInput(self.dom_nodes["file"]))
        if not text:
            return
        r = json.loads(text)
        if r.get("error"):
            self.file_note.text = r["error"]
            state.toast(r["error"], "error")
            return
        self.name_box.text = self.name_box.text or r["title"]
        self.part_dd.items = [("%s (%s)" % (p["name"], state.plural(p["count"], "note")), i) for i, p in enumerate(r["parts"])]
        self.part_field.visible = len(r["parts"]) > 1
        self.part_dd.selected_value = 0
        self._part(0)

    def _part(self, i):
        p = json.loads(str(window.PP.tune.part(i)))
        if p.get("error"):
            state.toast(p["error"], "error")
            return
        self.bpm_box.text = str(p["bpm"])
        self.editor.load(p["notes"], p["bpm"])
        self.file_note.text = "%d notes read. Where several sound together, the top one is taken. Play it, and fix what's off.%s" % (
            len(p["notes"]), " The song was longer: only the first part fits." if p["cut"] else "")

    @handle("part_dd", "change")
    def part_dd_change(self, **event_args):
        self._part(self.part_dd.selected_value)

    @handle("bpm_box", "change")
    def bpm_box_change(self, **event_args):
        self.editor.set_bpm(self._bpm())

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        r = state.call("melody_save", {"id": self.mid, "title": self.name_box.text, "bpm": self._bpm(), "notes": self.editor.notes(),
                                       "rights": bool(self.rights_check.checked)})
        if r:
            state.toast("Saved. You can set it as homework now.", "ok")
            router.go("teach")

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("Homework that uses it is closed, and its notes are deleted there too.", title="Delete this song?", buttons=[("Cancel", False), ("Delete", True)], role="app-dialog"):
            if state.call("melody_delete", self.mid):
                state.toast("Deleted", "ok")
                router.go("teach")
