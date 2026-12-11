from anvil import *

from ._anvil_designer import LandingTemplate
from ... import state


class Landing(LandingTemplate):
    """#landing, the front page: the promise, Pip singing Yankee Doodle on the stage (the hero), how a stop works,
    the eight cities, features, FAQ. Static copy lives in the template; only the live-mic button is handled here.
    The demo stops itself (and frees the microphone) when the page is hidden."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        me = state.me()
        self.guest_cta.visible = not me
        self.member_cta.visible = bool(me)
        state.live(self.live_note)

    @handle("live_button", "click")
    def live_button_click(self, **event_args):
        r = self.demo.go_live()
        if r is True:
            self.live_note.text = "Sing any note, low or high. Pip follows you. (Nothing is recorded.)"
            self.live_button.visible = False
        else:
            self.live_note.text = r
