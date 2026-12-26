from anvil import *

from ._anvil_designer import HarmonyRowTemplate
from ... import pp, router, state


class HarmonyRow(HarmonyRowTemplate):
    """One harmony stop: city, song, best stars, and whether the singer knows the tune yet."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        self.art.content = pp.art_postcard(i["region"], False)
        self.title_label.text = i["title"]
        self.city_label.text = i["city"] + ("" if i["knows"] else " · learn the tune first")
        n = int(i["stars"])
        self.stars_art.content = pp.art_stars(n, 18)
        self.stars_art.label = "Your best: %d of 3 stars" % n if i["played"] else "Not sung yet"
        state.set_attr(self.sing_button, "aria-label", "Sing the second voice of " + i["title"])

    @handle("sing_button", "click")
    def sing_button_click(self, **event_args):
        router.go("play", "harm:" + self.item["key"])
