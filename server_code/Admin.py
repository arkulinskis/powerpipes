"""Admin page callables: overview, users (make admin, disable), demo data. Admins only.
Feedback admin calls live in Feedback.py."""
import anvil.server
from anvil.tables import app_tables
import anvil.tables as tables

from . import common as C
from . import DemoData, Feedback


@anvil.server.callable(require_user=True)
def admin_overview():
    C.require_admin()
    return {"users": len([u for u in app_tables.users.search() if not u["is_demo"]]),
            "admins": len(app_tables.users.search(is_admin=True)),
            "feedback_new": Feedback.new_count(),
            "singers": len([s for s in app_tables.singers.search() if not s["is_demo"]]),
            "plays": len([s for s in app_tables.sessions.search() if not s["is_demo"]]),
            "demo": {"state": DemoData.state(), "counts": DemoData.counts()}}


@anvil.server.callable(require_user=True)
def admin_levels(include_demo=False):
    """Every trip stop and song: plays, singers, how many passed (half the notes or more) and the average stars.
    A stop many people fail is too hard: change it in Content.py."""
    C.require_admin()
    from . import Content
    plays: dict = {}
    players: dict = {}
    passed: dict = {}
    stars: dict = {}
    for s in app_tables.sessions.search():
        if s["is_demo"] and not include_demo:
            continue
        k = s["level"]
        plays[k] = plays.get(k, 0) + 1
        if s["user"] is not None:
            players.setdefault(k, set()).add(s["user"].get_id())
        if (s["score"] or 0) >= 0.5:
            passed[k] = passed.get(k, 0) + 1
        stars[k] = stars.get(k, 0) + (s["stars"] or 0)
    rows = []
    keys = list(Content.ORDER) + ["song:" + k for k in Content.SONG_ORDER] + ["harm:" + k for k in Content.HARMONY_ORDER] + ["warmup"]
    for k in keys:
        if k in Content.LEVELS:
            lv = Content.LEVELS[k]
            title, where = lv["title"], "%s, stop %d" % (Content.CITIES[lv["region"]][0], lv["n"])
        elif k.startswith("song:"):
            title, where = Content.SONGS[k[5:]]["title"], "Songbook"
        elif k.startswith("harm:"):
            title, where = Content.SONGS[k[5:]]["title"] + ", second voice", "Harmony"
        else:
            title, where = "Daily warm-up", "Practice"
        n = int(plays.get(k, 0))
        rows.append({"key": k, "title": title, "where": where, "plays": n, "players": len(players.get(k, ())),
                     "pass": int(round(100.0 * passed.get(k, 0) / n)) if n else 0,
                     "avg": (stars.get(k, 0) / float(n)) if n else 0})
    return {"rows": rows, "minutes": round(sum([(s["seconds"] or 0) for s in app_tables.sessions.search()
                                                if include_demo or not s["is_demo"]]) / 60.0)}


def _user(u):
    return {"id": u.get_id(), "email": u["email"], "name": C.name_of(u), "is_admin": C.is_admin(u),
            "enabled": u["enabled"] is not False, "joined": C.iso(u["signed_up"]), "last_seen": C.iso(u["last_seen"])}


@anvil.server.callable(require_user=True)
def list_users(query=None):
    C.require_admin()
    query = C.text(query, 80).lower()
    rows = [u for u in app_tables.users.search(tables.order_by("signed_up", ascending=False)) if not u["is_demo"]]
    if query:
        rows = [u for u in rows if query in (u["email"] or "").lower() or query in (u["display_name"] or "").lower()]
    return {"users": [_user(u) for u in rows[:200]], "total": len(rows)}


@anvil.server.callable(require_user=True)
def set_admin(user_id, flag):
    me = C.require_admin()
    u = C.row_by_id(app_tables.users, user_id)
    if u is None:
        return C.fail("That account no longer exists.")
    if u == me and not flag:
        return C.fail("You can't remove your own admin rights.")
    u["is_admin"] = bool(flag)
    return C.ok(user=_user(u))


@anvil.server.callable(require_user=True)
def set_enabled(user_id, flag):
    me = C.require_admin()
    u = C.row_by_id(app_tables.users, user_id)
    if u is None:
        return C.fail("That account no longer exists.")
    if u == me:
        return C.fail("You can't disable your own account.")
    u["enabled"] = bool(flag)
    return C.ok(user=_user(u))


@anvil.server.callable(require_user=True)
def demo_load():
    C.require_admin()
    DemoData.load()
    return C.ok(demo={"state": DemoData.state(), "counts": DemoData.counts()})


@anvil.server.callable(require_user=True)
def demo_remove():
    C.require_admin()
    DemoData.remove()
    return C.ok(demo={"state": DemoData.state(), "counts": DemoData.counts()})
