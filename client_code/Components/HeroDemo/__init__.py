from anvil import *
from anvil.js import window

from ._anvil_designer import HeroDemoTemplate
from ... import pp

# the first two lines of Yankee Doodle, in solfege (rel, beats, lyric, glide)
PHRASE = [[0, 1, "Yan-", None], [0, 1, "kee", None], [2, 1, "Doo-", None], [4, 1, "dle", None], [0, 1, "went", None],
          [4, 1, "to", None], [2, 1, "town", None], [-5, 1, "a-", None], [0, 1, "rid-", None], [0, 1, "ing", None],
          [2, 1, "on", None], [4, 1, "a", None], [0, 2, "po-", None], [-1, 2, "ny", None]]


class HeroDemo(HeroDemoTemplate):
    """Pip singing on the landing page. Starts when shown, stops (and frees the microphone) when hidden."""

    def __init__(self, **properties):
        self._stage = None
        super().__init__(**properties)

    @handle("", "show")
    def form_show(self, **event_args):
        if self._stage is None:
            level = {"key": "demo", "title": "Yankee Doodle", "scene": "ny", "do": 67,
                     "steps": [{"kind": "song", "title": "Yankee Doodle", "bpm": 112, "notes": PHRASE}]}
            self._stage = window.PP.Stage(self.dom_nodes["host"], pp.js(level),
                                          pp.js({"demo": True, "silent": True, "outfit": "scarf", "names": "off"}))
            self._stage.start()

    def go_live(self):
        if self._stage is None:
            return "The demo isn't running."
        r = self._stage.live()
        return True if r is True else str(r)

    @handle("", "hide")
    def form_hide(self, **event_args):
        if self._stage is not None:
            self._stage.destroy()
            self._stage = None
        pp.stop_mic()
