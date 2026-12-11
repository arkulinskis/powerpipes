from anvil import *

from ._anvil_designer import PostcardTileTemplate
from ... import pp


class PostcardTile(PostcardTileTemplate):
    """A postcard from a city: earned by passing every stop there."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        done = bool(i.get("done"))
        self.card_art.content = pp.art_postcard(i["key"], not done)
        self.card_art.label = ("Postcard from %s" % i.get("city")) if done else ("%s postcard, not earned yet" % i.get("city"))
        self.city_label.text = i.get("city") or ""
        self.note_label.text = i.get("title") if done else "%d of 5 stops" % (i.get("passed") or 0)
        self.classes["locked"] = not done
