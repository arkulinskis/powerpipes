from anvil import *
import anvil.media
import anvil.server
from anvil.js import window

from ._anvil_designer import StudentRowTemplate
from ... import state


class StudentRow(StudentRowTemplate):
    """One student of a homework, the same row the student sees about themselves."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        self._audio = None
        self.name_label.text = i["name"]
        self.done_label.text = "All %d done" % i["want"] if i["tries"] >= i["want"] else "%d of %d done" % (i["tries"], i["want"])
        self.clip_button.visible = i["clip"]
        self.attempts.show(i)

    @handle("clip_button", "click")
    def clip_button_click(self, **event_args):
        if self._audio is not None:
            self._audio.pause()
            self._audio = None
            self.clip_button.text = "Listen to the clip"
            return
        media = anvil.server.call("studio_clip", self.item["id"])
        if media is None:
            state.toast("The student deleted this clip.")
            self.clip_button.visible = False
            return
        with anvil.media.TempUrl(media) as url:
            blob = window.PP.wav.load(url)
        self._audio = window.PP.wav.player(blob)
        self._audio.play()
        self.clip_button.text = "Stop"

    @handle("remove_button", "click")
    def remove_button_click(self, **event_args):
        if confirm("Their name, attempts and clip are deleted.", title="Remove %s?" % self.item["name"], buttons=[("Cancel", False), ("Remove", True)], role="app-dialog"):
            if state.call("studio_remove_student", self.item["id"]):
                self.parent.raise_event("x-changed")
