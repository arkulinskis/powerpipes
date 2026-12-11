from anvil import *

from ._anvil_designer import OutfitTileTemplate
from ... import pp, state


class OutfitTile(OutfitTileTemplate):
    """Pip's wardrobe: one outfit. Unlocked ones can be picked (x-pick on the panel); locked ones say how many
    stars they need."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        have, on = bool(i.get("have")), bool(i.get("on"))
        self.pip_art.content = pp.art_pip(i["key"], "happy" if on else "")
        self.need_label.text = "Wearing now" if on else ("Pick" if have else "%d stars" % (i.get("need") or 0))
        self.classes["on"] = on
        self.classes["locked"] = not have
        state.set_attr(self, "aria-pressed", "true" if on else "false")
        if not have:
            state.set_attr(self, "aria-disabled", "true")
        state.set_attr(self, "aria-label", "%s%s" % (i.get("name") or "", "" if have else ", needs %d stars" % (i.get("need") or 0)))

    def tile_click(self, event):
        if self.item.get("have") and not self.item.get("on"):
            self.parent.raise_event("x-pick", key=self.item["key"])
