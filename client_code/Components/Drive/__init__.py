from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import DriveTemplate
from ... import pp


class Drive(DriveTemplate):
    """The trip as a real road: eight cities, forty little pipes, and the van where the singer is. The same cities are plain
    buttons beside it, so nothing needs the picture."""

    def __init__(self, **properties):
        self._d = None
        super().__init__(**properties)

    def show(self, data):
        if self._d is None:
            opts = pp.js({})
            opts.onPick = anvil.js.report_exceptions(lambda key, *a: self.raise_event("pick", key=str(key)))
            self._d = window.PPN.drive(self.dom_nodes["host"], opts)
        self._d.show(pp.js(data))

    @handle("", "hide")
    def form_hide(self, **event_args):
        if self._d is not None:
            self._d.stop()
            self._d = None
