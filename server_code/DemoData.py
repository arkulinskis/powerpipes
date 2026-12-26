"""Demo content, so the app never looks empty. Loaded automatically the first time anyone opens the app
(ensure_loaded), removed or reloaded from Admin -> Demo data. Removing it is remembered: it doesn't come back.

Demo users have is_demo=True and @example.com emails; they can't sign in (no password). Every demo row
is flagged is_demo=True, so remove() deletes exactly what load() added.
PowerPipes' demo: six fictional singers spread along the trip, on the leaderboard (opt-in for real people),
with progress, streaks and a few weeks of sessions so Admin -> Levels has numbers.
"""
import datetime as dt

import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C

DEMO_USERS = [
    ("Maya Chen", "maya.demo@example.com"),
    ("Theo Martin", "theo.demo@example.com"),
    ("Ines Ozola", "ines.demo@example.com"),
    ("Darnell Brooks", "darnell.demo@example.com"),
    ("Rosa Delgado", "rosa.demo@example.com"),
    ("Sam Whitfield", "sam.demo@example.com"),
]
# per demo singer: stops passed on the trip, range (MIDI low, high), outfit, streak, days since they last sang
DEMO_SINGERS = [
    (23, 57, 76, "beret", 9, 0),
    (14, 45, 66, "cowboy", 4, 0),
    (31, 60, 79, "shades", 15, 1),
    (8, 43, 64, "bowtie", 2, 0),
    (19, 53, 72, "headphones", 6, 1),
    (3, 48, 67, "scarf", 1, 3),
]
# Tables that hold demo rows (each has an is_demo column). Children before parents.
DEMO_TABLES = ["sessions", "progress", "singers"]


def state():
    return C.get_setting("demo", "never")  # "never" | "loaded" | "removed"


def ensure_loaded():
    """Call from the app's main data callables: loads the demo once, unless an admin removed it."""
    if state() == "never":
        _first_load()


@tables.in_transaction
def _first_load():
    # two first visits at the same moment: the second one waits, looks again and finds the examples there
    if state() == "never":
        load()


def load():
    remove(remember=False)
    users = []
    for name, email in DEMO_USERS:
        u = app_tables.users.get(email=email) or app_tables.users.add_row(email=email, enabled=False)
        u.update(display_name=name, is_demo=True, signed_up=C.now() - dt.timedelta(days=30))
        users.append(u)
    from . import Content
    from . import rules as R
    today = C.now().date()
    for ui, (passed, low, high, outfit, streak, ago) in enumerate(DEMO_SINGERS):
        u = users[ui]
        for li, key in enumerate(Content.ORDER[:passed]):
            score = 0.55 + ((li * 7 + ui * 3) % 10) / 22.0
            stars = R.stars_for(score)
            app_tables.progress.add_row(user=u, level=key, stars=stars, best=score, plays=1 + (li + ui) % 3,
                                        first_pass=C.now() - dt.timedelta(days=passed - li), updated=C.now(),
                                        is_demo=True)
            when = C.now() - dt.timedelta(days=passed - li, hours=ui)
            app_tables.sessions.add_row(user=u, level=key, kind="trip", score=score, stars=stars,
                                        seconds=150 + 20 * ((li + ui) % 5),
                                        detail={"steps": [{"kind": "hold", "score": score}, {"kind": "song", "score": score}]},
                                        day=when.date().isoformat(), when=when, is_demo=True)
        if passed < len(Content.ORDER):
            key = Content.ORDER[passed]
            when = C.now() - dt.timedelta(hours=3 + ui)
            app_tables.sessions.add_row(user=u, level=key, kind="trip", score=0.38, stars=0, seconds=170,
                                        detail={"steps": [{"kind": "echo", "score": 0.38}]},
                                        day=when.date().isoformat(), when=when, is_demo=True)
        last_day = (today - dt.timedelta(days=ago)).isoformat()
        v = R.voice_type(low, high)
        app_tables.singers.add_row(user=u, low=low, high=high, voice=v["key"] if v else None, outfit=outfit,
                                   settings={"board": True}, streak=streak, best_streak=streak + ui,
                                   last_day=last_day, minutes=passed * 3.2, breath=6 + ui * 1.5, badges=[],
                                   updated=C.now(), is_demo=True)
    C.set_setting("demo", "loaded")
    return counts()


def remove(remember=True):
    for name in DEMO_TABLES:
        for r in getattr(app_tables, name).search(is_demo=True):
            r.delete()
    for u in app_tables.users.search(is_demo=True):
        u.delete()
    if remember:
        C.set_setting("demo", "removed")
    return counts()


def counts():
    out = {"users": len(app_tables.users.search(is_demo=True))}
    for name in DEMO_TABLES:
        out[name] = len(getattr(app_tables, name).search(is_demo=True))
    return out
