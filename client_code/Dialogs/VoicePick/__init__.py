from anvil import *

from ._anvil_designer import VoicePickTemplate


class VoicePick(VoicePickTemplate):
    """Asked once before the first song when no range is known. Returns "low", "high", "kid" or "measure"."""

    @handle("low_button", "click")
    def low_button_click(self, **event_args):
        self.raise_event("x-close-alert", value="low")

    @handle("high_button", "click")
    def high_button_click(self, **event_args):
        self.raise_event("x-close-alert", value="high")

    @handle("kid_button", "click")
    def kid_button_click(self, **event_args):
        self.raise_event("x-close-alert", value="kid")

    @handle("measure_button", "click")
    def measure_button_click(self, **event_args):
        self.raise_event("x-close-alert", value="measure")
