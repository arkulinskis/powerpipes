from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import TourMapTemplate
from ... import pp


class TourMap(TourMapTemplate):
    """The road-trip map: 8 cities from New York to Hollywood, 5 stops each. The engine draws the SVG and reports
    which stop was picked; the page decides what happens (the stop's card, or "still locked")."""

    def __init__(self, **properties):
        self._map = None
        super().__init__(**properties)

    def draw(self, data):
        if self._map is None:
            self._map = window.PP.map.mount(self.dom_nodes["host"], pp.js(data), anvil.js.report_exceptions(self._pick))
        else:
            self._map.update(pp.js(data))

    def scroll_to_current(self):
        if self._map is not None:
            self._map.scrollToCurrent()

    def _pick(self, key, *rest):
        self.raise_event("pick", key=str(key))

    @handle("", "hide")
    def form_hide(self, **event_args):
        if self._map is not None:
            self._map.destroy()
            self._map = None
