from anvil import *

from ._anvil_designer import HomeworkRowTemplate
from ... import router, state


class HomeworkRow(HomeworkRowTemplate):
    """One homework on the teacher's page."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        self.title_label.text = i["title"]
        bits = [] if i["title"] == i["what"] else [i["what"]]
        bits.append("%d of %s done" % (i["done"], state.plural(i["students"], "student")) if i["students"] else "nobody has joined yet")
        if i["due"]:
            bits.append("until " + state.short_date(i["due"]))
        if i["closed"]:
            bits.append("closed")
        self.info_label.text = " · ".join(bits)
        self.code_label.text = i["code"]
        state.set_attr(self.open_button, "aria-label", "Open " + i["title"])

    @handle("open_button", "click")
    def open_button_click(self, **event_args):
        router.go("teach", self.item["id"])
