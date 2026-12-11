from anvil import *

from ._anvil_designer import SkillRowTemplate


class SkillRow(SkillRowTemplate):
    """One skill meter (pitch, memory, songs, breath): the average score of your last steps of that kind."""

    def __init__(self, **properties):
        super().__init__(**properties)
        v = self.item.get("value")
        self.value_label.text = "Not yet" if v is None else "%d%%" % v
        self.dom_nodes["fill"].style.width = "%d%%" % (v or 0)
