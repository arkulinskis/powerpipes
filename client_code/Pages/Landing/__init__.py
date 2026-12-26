from anvil import *

from ._anvil_designer import LandingTemplate
from ... import lifetime, state

# The app's pitch video on the Addanapp YouTube channel (APP_MAKER/youtube/manifest.json), first frame in the Watch section.
YT_VIDEO = "YsYrCtXC-ko"
# The step-by-step how-to video (APP_MAKER/youtube/watch_both.py), the second frame in the Watch section.
YT_HOWTO = "f1IaFqj770k"


# An example line for "See the slide" (marked as an example on the page): so mi fa so do', with a scoop, a clean note, a low
# note, a clean one and a late slide up to the high do.
EXAMPLE = [(67, "Slide", 1.0, "scoop"), (64, "in-", 1.0, "clean"), (65, "to", 1.0, "low"), (67, "the", 1.0, "clean"), (72, "note", 2.0, "rise")]
EXAMPLE_ROW = {"tries": 4, "best": 0.82, "last": "2026-12-24", "notes": [
    {"m": 60, "n": 10, "good": 10, "kind": ""}, {"m": 62, "n": 8, "good": 7, "kind": "scoop"}, {"m": 64, "n": 8, "good": 6, "kind": "scoop"},
    {"m": 65, "n": 8, "good": 3, "kind": "low"}, {"m": 67, "n": 10, "good": 9, "kind": ""}, {"m": 69, "n": 4, "good": 1, "kind": "scoop"}], "attempts": []}


def example_line():
    notes, sung, t = [], [], 0.6
    for m, word, beats, how in EXAMPLE:
        dur = beats * 0.62
        notes.append({"m": m, "g": None, "t0": t, "t1": t + dur, "lyric": word, "score": 0.9 if how == "clean" else 0.5})
        for k in range(int(dur / 0.03)):
            x = k * 0.03
            d = {"scoop": -2.2 * max(0, 1 - x / 0.34), "rise": -4.5 * max(0, 1 - x / 0.5), "low": -0.55}.get(how, 0.0)
            wave = 0.1 if (k // 3) % 2 else -0.1
            if x < dur - 0.06:
                sung.append([round(t + x, 3), round(m + d + wave, 2)])
        t += dur
    return [{"i": 0, "kind": "song", "title": "Example", "exact": True, "latency": 0, "notes": notes, "sung": sung}]


class Landing(LandingTemplate):
    """#landing, the front page: the playable road in 3D, how a stop works with the live stage, "See the slide" with an example
    line, the teacher studio, the eight cities, what else there is, questions, the Watch section (pitch + how-to videos).
    Static copy lives in the template. Everything stops itself (and frees the microphone) when the page is hidden."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        me = state.me()
        self.guest_cta.visible = not me
        self.member_cta.visible = bool(me)
        self.price_line.visible = False
        self.sample.show(EXAMPLE_ROW)
        self.dom_nodes["yt_cover"].addEventListener("click", self._play)
        self.dom_nodes["yt_cover_howto"].addEventListener("click", self._play_howto)

    @handle("", "show")
    def form_show(self, **event_args):
        self.slide_demo.show(example_line(), 60, {"names": "solfege", "fold": False, "tol": 50})
        s = lifetime.status()
        if s.get("gate"):   # payments are on: say what the one paid thing is and what it costs
            self.price_label.text = "Free for 3 students a homework. The full studio is $%s once, no subscription" % s.get("price")
            self.price_line.visible = True
            self.free_label.text = "Yes. Every city, song, duet and practice tool is free, with no ads. Teachers can set homework for three students at a time; the full teacher studio (40 students a homework, 60 songs of your own) is one payment of $%s." % s.get("price")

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
