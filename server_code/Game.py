"""The trip for signed-in singers: progress per stop, the singer's voice and settings, finishing a level, streaks,
badges, the leaderboard (opt-in) and bringing a guest's trip into a new account.

Guests play the same game in their browser (client_code/game.py keeps it there with the same rules.py); when they
sign up, import_guest() merges it in. The browser scores the singing (it hears the microphone); the server checks the
level exists, stores the best result and works out stars, streak and unlocks with rules.py.
"""
import datetime as dt

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Content
from . import rules as R

DEFAULT_SETTINGS = R.DEFAULT_SETTINGS
REGION_LEVELS = [[r["key"], [lv["key"] for lv in r["levels"]]] for r in Content.REGIONS]


def _today(day):
    """The singer's own date ("YYYY-MM-DD" from the browser), trusted within a day of the server's."""
    utc = C.now().date()
    try:
        d = dt.date.fromisoformat(str(day)[:10])
        if abs((d - utc).days) <= 1:
            return d.isoformat()
    except Exception:
        pass
    return utc.isoformat()


def singer_row(user, create=True):
    row = app_tables.singers.get(user=user)
    if row is None and create:
        row = app_tables.singers.add_row(user=user, low=None, high=None, voice=None, outfit="scarf",
                                         settings=dict(DEFAULT_SETTINGS), streak=0, best_streak=0, last_day=None,
                                         minutes=0, breath=0, badges=[], updated=C.now(), is_demo=False)
    return row


def _singer(row, today=None):
    s = dict(DEFAULT_SETTINGS)
    s.update(row["settings"] or {})
    return {"low": row["low"], "high": row["high"], "voice": row["voice"], "outfit": row["outfit"] or "scarf",
            "settings": s, "streak": R.streak_now(row["last_day"], row["streak"] or 0, today or C.now().date().isoformat(), s.get("cover")),
            "best_streak": row["best_streak"] or 0, "last_day": row["last_day"], "minutes": round(row["minutes"] or 0, 1),
            "breath": row["breath"] or 0, "badges": list(row["badges"] or [])}


def _progress(user):
    out = {}
    for r in app_tables.progress.search(user=user):
        out[r["level"]] = {"stars": r["stars"] or 0, "best": r["best"] or 0, "plays": r["plays"] or 0}
    return out


def _sessions(user, limit=60):
    rows = app_tables.sessions.search(tables.order_by("when", ascending=False), user=user)
    out = []
    for r in rows:
        if len(out) >= limit:
            break
        d = r["detail"] or {}
        out.append({"kind": r["kind"], "level": r["level"], "steps": d.get("steps") or [], "day": r["day"],
                    "seconds": r["seconds"] or 0, "score": r["score"] or 0})
    return out


def _days(sessions, today, n=14):
    """Minutes sung on each of the last n days (oldest first)."""
    per = {}
    for s in sessions:
        per[s["day"]] = per.get(s["day"], 0) + (s["seconds"] or 0) / 60.0
    t = dt.date.fromisoformat(today)
    out = []
    for i in range(n - 1, -1, -1):
        d = (t - dt.timedelta(days=i)).isoformat()
        out.append({"day": d, "minutes": round(per.get(d, 0), 1)})
    return out


@anvil.server.callable(require_user=True)
def get_trip(day=None):
    """The signed-in singer's trip: progress per stop and the singer (range, outfit, settings, streak)."""
    me = C.require_user()
    today = _today(day)
    row = singer_row(me)
    prog = _progress(me)
    return {"singer": _singer(row, today), "progress": prog,
            "stars": sum((prog.get(k) or {}).get("stars", 0) for k in Content.ORDER)}


@anvil.server.callable(require_user=True)
def get_voice(day=None):
    """Everything for the Voice page: the singer, the summary (badges, outfits, postcards, skills) and 14 days."""
    me = C.require_user()
    today = _today(day)
    row = singer_row(me)
    prog = _progress(me)
    sessions = _sessions(me, 200)
    singer = _singer(row, today)
    return {"singer": singer, "progress": prog,
            "summary": R.summary(prog, singer, sessions, Content.ORDER, REGION_LEVELS), "days": _days(sessions, today)}


@anvil.server.callable(require_user=True)
def save_singer(changes):
    """Range (low/high in MIDI), outfit and settings. Only known keys and values are kept."""
    me = C.require_user()
    if not isinstance(changes, dict):
        return C.fail("Nothing to save.")
    row = singer_row(me)
    upd: dict = {}
    if "low" in changes or "high" in changes:
        try:
            low, high = int(changes.get("low")), int(changes.get("high"))
        except (TypeError, ValueError):
            return C.fail("That range doesn't look right.")
        if not (28 <= low < high <= 96) or high - low < 3:
            return C.fail("That range doesn't look right. Try measuring it again.")
        v = R.voice_type(low, high)
        upd.update(low=low, high=high, voice=v["key"] if v else None)
    if "voice_preset" in changes:
        pre = R.PRESETS.get(str(changes["voice_preset"]))
        if pre is None:
            return C.fail("Unknown voice.")
        v = R.voice_type(pre[0], pre[1])
        upd.update(low=pre[0], high=pre[1], voice=v["key"] if v else None)
    if "outfit" in changes:
        o = str(changes["outfit"])
        stars = sum(r["stars"] or 0 for r in app_tables.progress.search(user=me) if r["level"] in Content.LEVELS)
        if o not in R.outfits_for(stars):
            return C.fail("Pip hasn't unlocked that outfit yet.")
        upd["outfit"] = o
    if isinstance(changes.get("settings"), dict):
        upd["settings"] = R.clean_settings(row["settings"], changes["settings"])
    if upd:
        upd["updated"] = C.now()
        row.update(**upd)
    return C.ok(singer=_singer(row))


def _record(me, key, score, seconds, breath, today, steps):
    """Store one finished level; returns what changed for the Results dialog."""
    row = singer_row(me)
    before = R.summary(_progress(me), _singer(row, today), [], Content.ORDER, REGION_LEVELS)
    stars = R.stars_for(score)
    p = app_tables.progress.get(user=me, level=key)
    new_best = False
    if p is None:
        p = app_tables.progress.add_row(user=me, level=key, stars=stars, best=score, plays=1,
                                        first_pass=C.now() if stars else None, updated=C.now(), is_demo=False)
        new_best = True
    else:
        if score > (p["best"] or 0):
            new_best = True
        p.update(stars=max(stars, p["stars"] or 0), best=max(score, p["best"] or 0), plays=(p["plays"] or 0) + 1,
                 updated=C.now())
        if stars and p["first_pass"] is None:
            p["first_pass"] = C.now()
    kind = "song" if key.startswith(("song:", "harm:")) else "warmup" if key == "warmup" else "trip"
    app_tables.sessions.add_row(user=me, level=key, kind=kind, score=score, stars=stars, seconds=seconds,
                                detail={"steps": steps}, day=today, when=C.now(), is_demo=False)
    streak = R.streak_after(row["last_day"], row["streak"] or 0, today, (row["settings"] or {}).get("cover"))
    row.update(streak=streak, best_streak=max(streak, row["best_streak"] or 0), last_day=today,
               minutes=(row["minutes"] or 0) + seconds / 60.0, breath=max(row["breath"] or 0, breath), updated=C.now())
    after = R.summary(_progress(me), _singer(row, today), [], Content.ORDER, REGION_LEVELS)
    new_badges = [b for b in after["badges"] if b not in (row["badges"] or [])]
    if new_badges:
        row["badges"] = list(row["badges"] or []) + new_badges
    return {"key": key, "stars": stars, "best_stars": p["stars"], "best": p["best"], "score": score, "new_best": new_best,
            "streak": streak, "total_stars": after["stars"],
            "new_outfits": [o for o in after["outfits"] if o not in before["outfits"]],
            "new_cities": [c for c in after["cities"] if c not in before["cities"]],
            "new_badges": new_badges, "next_outfit": after["next_outfit"]}


def _clean_steps(steps):
    out = []
    for s in (steps or [])[:20]:
        if isinstance(s, dict) and s.get("kind") in ("hold", "scale", "echo", "slide", "song", "harmony", "breath", "free"):
            try:
                out.append({"kind": s["kind"], "score": max(0.0, min(1.0, float(s.get("score") or 0)))})
            except (TypeError, ValueError):
                pass
    return out


def _valid_key(key):
    key = str(key or "")
    return key if (key in Content.LEVELS or key == "warmup" or (key.startswith("song:") and key[5:] in Content.SONGS)
                   or (key.startswith("harm:") and key[5:] in Content.HARMONY)) else None


@anvil.server.callable(require_user=True)
def finish_level(key, score, seconds=0, breath=0, day=None, steps=None):
    """The browser finished a level (any stars, even none: plays and minutes count). Returns the Results data."""
    me = C.require_user()
    key = _valid_key(key)
    if key is None:
        return C.fail("That level doesn't exist.")
    if key in Content.LEVELS and not R.level_open(Content.ORDER, _progress(me), key):
        return C.fail("That stop is still locked.")
    try:
        score = max(0.0, min(1.0, float(score)))
        seconds = max(0.0, min(1800.0, float(seconds or 0)))
        breath = max(0.0, min(120.0, float(breath or 0)))
    except (TypeError, ValueError):
        return C.fail("That result doesn't look right.")
    return C.ok(result=_record(me, key, round(score, 3), seconds, breath, _today(day), _clean_steps(steps)))


@anvil.server.callable(require_user=True)
def import_guest(data):
    """Bring the trip a guest played in this browser into their new account (best of both, nothing lost)."""
    me = C.require_user()
    if not isinstance(data, dict):
        return C.fail("Nothing to bring over.")
    prog = data.get("progress") if isinstance(data.get("progress"), dict) else {}
    n = 0
    for key, v in list(prog.items())[:120]:
        key = _valid_key(key)
        if key is None or not isinstance(v, dict):
            continue
        try:
            best = max(0.0, min(1.0, float(v.get("best") or 0)))
            plays = max(0, min(999, int(v.get("plays") or 0)))
        except (TypeError, ValueError):
            continue
        stars = R.stars_for(best)
        p = app_tables.progress.get(user=me, level=key)
        if p is None:
            app_tables.progress.add_row(user=me, level=key, stars=stars, best=best, plays=plays,
                                        first_pass=C.now() if stars else None, updated=C.now(), is_demo=False)
        else:
            p.update(stars=max(stars, p["stars"] or 0), best=max(best, p["best"] or 0), plays=(p["plays"] or 0) + plays)
        n += 1
    row = singer_row(me)
    s = data.get("singer") if isinstance(data.get("singer"), dict) else {}
    upd: dict = {}
    try:
        if s.get("low") and s.get("high") and not row["low"]:
            low, high = int(s["low"]), int(s["high"])
            if 28 <= low < high <= 96:
                v = R.voice_type(low, high)
                upd.update(low=low, high=high, voice=v["key"] if v else None)
        upd["minutes"] = (row["minutes"] or 0) + max(0.0, min(600.0, float(s.get("minutes") or 0)))
        upd["breath"] = max(row["breath"] or 0, max(0.0, min(120.0, float(s.get("breath") or 0))))
        if s.get("last_day") and not row["last_day"]:
            upd.update(last_day=str(s["last_day"])[:10], streak=max(0, min(400, int(s.get("streak") or 0))),
                       best_streak=max(row["best_streak"] or 0, max(0, min(400, int(s.get("best_streak") or 0)))))
    except (TypeError, ValueError):
        pass
    if isinstance(s.get("settings"), dict):
        upd["settings"] = R.clean_settings(row["settings"], s["settings"])
        if R._day(s["settings"].get("cover")):
            upd["settings"]["cover"] = str(s["settings"]["cover"])[:10]
    if upd:
        row.update(**upd)
    return C.ok(levels=n)


@anvil.server.callable(require_user=True)
def rest_stop(seconds=0, day=None):
    """The singer stopped for a rest: today counts for the streak, the minutes are kept, and tomorrow may be a day off
    without breaking the streak. Nothing else changes (no stars or bests are touched)."""
    me = C.require_user()
    try:
        seconds = max(0.0, min(1800.0, float(seconds or 0)))
    except (TypeError, ValueError):
        return C.fail("That didn't look right.")
    today, row = _today(day), singer_row(me)
    old = dict(row["settings"] or {})
    streak = R.streak_after(row["last_day"], row["streak"] or 0, today, old.get("cover"))
    old["cover"] = R.cover_day(today)
    row.update(streak=streak, best_streak=max(streak, row["best_streak"] or 0), last_day=today, settings=old,
               minutes=(row["minutes"] or 0) + seconds / 60.0, updated=C.now())
    return C.ok(streak=streak)


def _short_name(user):
    """First name and initial, only from a name the person typed (never from their email address)."""
    parts = (user["display_name"] or "").split()
    if not parts or "@" in parts[0]:
        return "A singer"
    return parts[0][:16] + (" " + parts[-1][0] + "." if len(parts) > 1 else "")


@anvil.server.callable
def get_board():
    """The leaderboard: only singers who switched it on (and the demo singers), first name + initial, stars on the
    trip and the current streak. Anyone may read it."""
    from . import DemoData, Duets
    DemoData.ensure_loaded()
    Duets.purge()  # ended duets are deleted on the next visit to the trip, whoever comes
    today = C.now().date().isoformat()
    stars: dict = {}
    for p in app_tables.progress.search():
        if p["level"] in Content.LEVELS and p["user"] is not None:
            uid = p["user"].get_id()
            stars[uid] = stars.get(uid, 0) + (p["stars"] or 0)
    rows: list = []
    for s in app_tables.singers.search():
        u = s["user"]
        if u is None or not ((s["settings"] or {}).get("board") or s["is_demo"]):
            continue
        row: dict = {"name": _short_name(u), "demo": bool(s["is_demo"]), "stars": stars.get(u.get_id(), 0), "outfit": s["outfit"] or "scarf",
                     "streak": R.streak_now(s["last_day"], s["streak"] or 0, today, (s["settings"] or {}).get("cover")), "me": u == C.me()}
        rows.append(row)
    rows.sort(key=lambda r: (-r["stars"], -r["streak"], r["name"]))
    for i, r in enumerate(rows):
        r["rank"] = i + 1
    return {"rows": rows[:8]}
