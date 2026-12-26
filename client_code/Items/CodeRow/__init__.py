from anvil import *

from ._anvil_designer import CodeRowTemplate
from ... import router


class CodeRow(CodeRowTemplate):
    """A homework this browser already joined."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.code_label.text = "Homework " + self.item

    @handle("open_button", "click")
    def open_button_click(self, **event_args):
        router.go("homework", self.item)
