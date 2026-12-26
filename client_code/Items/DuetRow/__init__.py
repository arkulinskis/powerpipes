from anvil import *

from ._anvil_designer import DuetRowTemplate
from ... import router, state


class DuetRow(DuetRowTemplate):
    """One of my duets."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        self.title_label.text = i["title"]
        self.info_label.text = ("%s has sung the other part" % i["name2"] if i["answered"] else "Waiting for the other part") + \
            ". Deletes itself on %s." % state.short_date(i["expires"])

    @handle("open_button", "click")
    def open_button_click(self, **event_args):
        router.go("duet", self.item["key"])
