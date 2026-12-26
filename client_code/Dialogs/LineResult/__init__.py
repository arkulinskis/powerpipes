from anvil import *
from anvil.js import window

from ._anvil_designer import LineResultTemplate
from ... import game, homework, pp, state


class LineResult(LineResultTemplate):
    """After practice or homework: your line over the notes, then what to do next (ways = [(label, value), ...], the
    first is the main button). For homework with a recording: listen first, and send it only with the button."""

    def __init__(self, level, result, text, ways, rec=None, code=None, **properties):
        super().__init__(**properties)
        self._rec: dict = {"js": rec}   # the stage's recording, a JS object
        self._code, self._url = code, None
        self._lines = result.get("lines") or []
        self._do = level.get("do") or 60
        self.head_label.text = level.get("title") or "Your line"
        self.text_label.text = text
        self.clip_box.visible = rec is not None
        if rec is not None:
            self.clip_text.text = "%d seconds, only in this page so far. If you send it, your teacher can listen to it for 60 days, and you can delete it any time on the homework page. Closing this window throws it away." % int(rec.seconds)
        for i, (label, value) in enumerate(ways):
            b = Button(text=label, role=["btn", "btn-primary"] if i == 0 else ["btn"])
            b.tag = value
            b.add_event_handler("click", self._go)
            self.ways_panel.add_component(b)

    @handle("", "show")
    def form_show(self, **event_args):
        self.view.show(self._lines, self._do, game.settings())

    def _go(self, sender, **event_args):
        self._stop()
        self.raise_event("x-close-alert", value=sender.tag)

    def _stop(self):
        if self._url is not None:
            self._url.pause()
            self._url = None

    @handle("listen_button", "click")
    def listen_button_click(self, **event_args):
        if self._url is not None:
            self._stop()
            self.listen_button.text = "Listen"
            return
        self._url = window.PP.wav.player(self._rec["js"].blob)
        self._url.onended = lambda *a: self._ended()
        self._url.play()
        self.listen_button.text = "Stop"

    def _ended(self):
        self._url = None
        self.listen_button.text = "Listen"

    @handle("send_button", "click")
    def send_button_click(self, **event_args):
        if homework.send_clip(self._code, self._rec["js"].blob):
            self.send_button.enabled = False
            self.send_button.text = "Sent"
            state.toast("Your teacher can listen to it now.", "ok")
