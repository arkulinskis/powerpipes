from anvil import *

from ._anvil_designer import LandingTemplate
from ... import state

# The app's pitch video on the Addanapp YouTube channel (APP_MAKER/youtube/manifest.json), first frame in the Watch section.
YT_VIDEO = "YsYrCtXC-ko"
# The step-by-step how-to video (APP_MAKER/youtube/watch_both.py), the second frame in the Watch section.
YT_HOWTO = "f1IaFqj770k"


class Landing(LandingTemplate):
    """#landing, the front page: the promise, Pip singing Yankee Doodle on the stage (the hero), how a stop works,
    the Watch section (pitch + how-to videos), the eight cities, features, FAQ. Static copy lives in the template;
    only the live-mic button and the click-to-play videos are handled here.
    The demo stops itself (and frees the microphone) when the page is hidden."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        me = state.me()
        self.guest_cta.visible = not me
        self.member_cta.visible = bool(me)
        state.live(self.live_note)
        self.dom_nodes["yt_cover"].addEventListener("click", self._play)
        self.dom_nodes["yt_cover_howto"].addEventListener("click", self._play_howto)

    def _embed(self, node, vid, title):
        """Swap a video's cover for YouTube's player (privacy-enhanced); nothing loads from YouTube before the click."""
        self.dom_nodes[node].innerHTML = (
            '<iframe src="https://www.youtube-nocookie.com/embed/' + vid + '?autoplay=1&rel=0&playsinline=1" '
            'title="' + title + '" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen '
            'referrerpolicy="strict-origin-when-cross-origin"></iframe>')

    def _play(self, event):
        self._embed("yt_frame", YT_VIDEO, "PowerPipes video")

    def _play_howto(self, event):
        self._embed("yt_frame_howto", YT_HOWTO, "PowerPipes how-to video")

    @handle("live_button", "click")
    def live_button_click(self, **event_args):
        r = self.demo.go_live()
        if r is True:
            self.live_note.text = "Sing any note, low or high. Pip follows you. (Nothing is recorded.)"
            self.live_button.visible = False
        else:
            self.live_note.text = r
