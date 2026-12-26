from anvil import *

from ._anvil_designer import CityButtonTemplate


class CityButton(CityButtonTemplate):
    """One city under the road: its name and stars; the pressed one is shown below."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        self.dom_nodes["name"].textContent = i["city"]
        self.dom_nodes["info"].textContent = "you are here" if i["here"] else "%d of 15 stars" % i["stars"]
        self.dom_nodes["b"].setAttribute("aria-pressed", "true" if i["on"] else "false")
        self.dom_nodes["b"].setAttribute("data-key", i["key"])
        self.classes.update({"here": i["here"]})

    def pick(self, event):
        self.parent.raise_event("x-city", key=self.item["key"])
