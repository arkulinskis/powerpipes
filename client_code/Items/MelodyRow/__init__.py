from anvil import *

from ._anvil_designer import MelodyRowTemplate
from ... import router, state


class MelodyRow(MelodyRowTemplate):
    """One of the teacher's own songs."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        self.title_label.text = i["title"]
        self.info_label.text = "%s, %d beats a minute" % (state.plural(i["count"], "note"), i["bpm"])

    @handle("sing_button", "click")
    def sing_button_click(self, **event_args):
        router.go("play", "mel:" + self.item["id"])

    @handle("edit_button", "click")
    def edit_button_click(self, **event_args):
        router.go("melody", self.item["id"])
