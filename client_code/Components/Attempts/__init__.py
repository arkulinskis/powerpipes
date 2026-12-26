import json

from anvil import *
from anvil.js import window

from ._anvil_designer import AttemptsTemplate
from ... import homework, state


class Attempts(AttemptsTemplate):
    """What a teacher and the student both see: attempts, the piano with every sung note coloured, the notes that need work."""

    def show(self, row):
        if not row["tries"]:
            self.sum_label.text = "No attempts yet."
            self.keys_art.content = ""
            self.notes_label.text = ""
            self.tries_label.text = ""
            return
        self.sum_label.text = "%s, best %d%%, last on %s" % (state.plural(row["tries"], "attempt"), int(round(100 * row["best"])), state.short_date(row["last"]))
        self.keys_art.content = str(window.PP.art.keys(json.dumps(row["notes"])))
        lines = homework.note_lines(row["notes"])
        self.keys_art.label = "Piano with the sung notes. " + ("Needs work: " + "; ".join(lines) if lines else "No weak spots: every note landed at least 8 times in 10.")
        self.notes_label.text = "\n".join(lines) if lines else "No weak spots: every note landed at least 8 times in 10."
        self.tries_label.text = ", ".join(["%s: %d%% (%d of %d notes)" % (state.short_date(a["day"]), int(round(100 * a["score"])), a["hit"], a["total"])
                                          for a in row.get("attempts") or []])
