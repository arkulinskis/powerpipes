"""The trip as the pages see it, the same for guests and accounts.

Guests keep everything in this browser (localStorage "powerpipes.guest": progress, singer, sessions) and play by the
same rules.py the server uses; signed-in singers read and write through server_code/Game.py. When a guest signs up,
auth.py calls bring_guest_over() and the local trip moves into the account.

    content()                 the trip, cities, songs (one JSON string from the server, kept in this browser by version)
    trip()                    {"singer", "progress", "stars"} (cached until something changes)
    status(key)               "done" | "open" | "locked" for a stop
    next_stop()               the first open stop without a star (or the last stop)
    level(key)                a playable level with "do" set for this singer's range
    finish(key, result)       store a finished level -> the Results dict
    save_singer(changes)      range / voice preset / outfit / settings
    voice()                   everything the Voice page shows
"""
import json

import anvil.server

from . import pp, rules, state

_G: dict = {"content": None, "trip": None}
GUEST_KEY = "guest"
EMPTY_GUEST = {"progress": {}, "singer": {"low": None, "high": None, "voice": None, "outfit": "scarf",
                                          "settings": {}, "streak": 0, "best_streak": 0, "last_day": None,
                                          "minutes": 0, "breath": 0, "badges": []}, "sessions": []}


# ------------------------------------------------------------------------------------------ content
def content():
    if _G["content"] is None:
        cached = pp.store_get("content") or {}
        r = anvil.server.call("get_content", cached.get("version"))
        if r.get("json"):
            pp.store_set("content", {"version": r["version"], "json": r["json"]})
            text = r["json"]
        else:
            text = cached.get("json")
        c = json.loads(str(text))
        c["levels"] = {}
        for reg in c["regions"]:
            for lv in reg["levels"]:
                c["levels"][lv["key"]] = lv
        c["region_levels"] = [[reg["key"], [lv["key"] for lv in reg["levels"]]] for reg in c["regions"]]
        _G["content"] = c
    return _G["content"]


def region_of(key):
    lv = content()["levels"].get(key)
    return lv["region"] if lv else ""


def region(rkey):
    for reg in content()["regions"]:
        if reg["key"] == rkey:
            return reg
    return None


def song(skey):
    for s in content()["songs"]:
        if s["key"] == skey:
            return s
    return None


# ------------------------------------------------------------------------------------------ guest storage
def _guest():
    g = pp.store_get(GUEST_KEY)
    if not isinstance(g, dict):
        g = json.loads(json.dumps(EMPTY_GUEST))
    for k in EMPTY_GUEST:
        if k not in g:
            g[k] = json.loads(json.dumps(EMPTY_GUEST[k]))
    return g


def _save_guest(g):
    g["sessions"] = (g.get("sessions") or [])[:120]
    pp.store_set(GUEST_KEY, g)


def has_guest_trip():
    g = pp.store_get(GUEST_KEY)
    return isinstance(g, dict) and bool(g.get("progress") or (g.get("singer") or {}).get("low"))


def _guest_singer(g):
    s = dict(g["singer"])
    s["settings"] = rules.clean_settings(s.get("settings"), {})
    s["streak"] = rules.streak_now(s.get("last_day"), s.get("streak") or 0, pp.today())
    return s


# ------------------------------------------------------------------------------------------ the trip
def forget():
    _G["trip"] = None


def trip():
    if _G["trip"] is None:
        if state.me():
            _G["trip"] = anvil.server.call("get_trip", pp.today())
        else:
            g = _guest()
            prog = g["progress"]
            _G["trip"] = {"singer": _guest_singer(g), "progress": prog,
                          "stars": sum([(prog.get(k) or {}).get("stars", 0) for k in content()["order"]])}
    return _G["trip"]


def singer():
    return trip()["singer"]


def settings():
    return rules.clean_settings(singer().get("settings"), {})


def progress():
    return trip()["progress"]


def status(key):
    prog = progress()
    if ((prog.get(key) or {}).get("stars") or 0) >= 1:
        return "done"
    return "open" if rules.level_open(content()["order"], prog, key) else "locked"


def next_stop():
    order = content()["order"]
    for k in order:
        if status(k) == "open":
            return k
    return order[-1]


def map_data():
    prog = progress()
    regions = []
    for reg in content()["regions"]:
        levels = []
        for lv in reg["levels"]:
            levels.append({"key": lv["key"], "n": lv["n"], "title": lv["title"], "boss": lv["boss"],
                           "status": status(lv["key"]), "stars": (prog.get(lv["key"]) or {}).get("stars") or 0})
        regions.append({"key": reg["key"], "title": reg["title"], "levels": levels,
                        "locked": levels[0]["status"] == "locked"})
    return {"regions": regions, "current": next_stop(), "outfit": singer().get("outfit") or "scarf"}


def has_range():
    s = singer()
    return bool(s.get("low") and s.get("high"))


def level(key):
    """A playable level: the stop/song/warm-up with "do" chosen for this singer and the city's scenery."""
    c = content()
    if key in c["levels"]:
        lv = dict(c["levels"][key])
        rels = []
        for st in lv["steps"]:
            for n in st.get("notes") or []:
                if n[0] is not None:
                    rels.append(n[0])
                if n[3] is not None:
                    rels.append(n[3])
        lv["rmin"], lv["rmax"] = (min(rels), max(rels)) if rels else (0, 7)
    else:
        lv = anvil.server.call("get_level", key, pp.today())
        if lv is None:
            return None
    s = singer()
    low, high = s.get("low") or 55, s.get("high") or 74
    lv["do"] = rules.do_for(lv["rmin"], lv["rmax"], low, high)
    lv["scene"] = lv.get("region") or ("hw" if key.startswith("song:") else "ny")
    return lv


def finish(key, result):
    """result = the stage's {score, seconds, breath, steps}. Returns the Results dict (same shape for guests)."""
    if state.me():
        r = state.call("finish_level", key, result.get("score", 0), result.get("seconds", 0), result.get("breath", 0),
                       pp.today(), result.get("steps") or [])
        forget()
        return r["result"] if r else None
    g = _guest()
    c = content()
    order, prog = c["order"], g["progress"]
    if key in c["levels"] and not rules.level_open(order, prog, key):
        return None
    s = _guest_singer(g)
    before = rules.summary(prog, s, [], order, c["region_levels"])
    score = max(0.0, min(1.0, float(result.get("score") or 0)))
    stars = rules.stars_for(score)
    old = prog.get(key) or {}
    new_best = score > (old.get("best") or 0) or not old
    prog[key] = {"stars": max(stars, old.get("stars") or 0), "best": max(score, old.get("best") or 0),
                 "plays": (old.get("plays") or 0) + 1}
    today = pp.today()
    gs = g["singer"]
    streak = rules.streak_after(gs.get("last_day"), gs.get("streak") or 0, today)
    gs["streak"], gs["last_day"] = streak, today
    gs["best_streak"] = max(streak, gs.get("best_streak") or 0)
    gs["minutes"] = round((gs.get("minutes") or 0) + float(result.get("seconds") or 0) / 60.0, 2)
    gs["breath"] = max(gs.get("breath") or 0, float(result.get("breath") or 0))
    kind = "song" if key.startswith("song:") else "warmup" if key == "warmup" else "trip"
    steps = [{"kind": st.get("kind"), "score": st.get("score")} for st in (result.get("steps") or [])
             if st.get("kind") in ("hold", "scale", "echo", "slide", "song", "breath", "free")]
    g["sessions"] = [{"kind": kind, "level": key, "steps": steps, "day": today,
                      "seconds": float(result.get("seconds") or 0), "score": score}] + (g.get("sessions") or [])
    after = rules.summary(prog, _guest_singer(g), [], order, c["region_levels"])
    new_badges = [b for b in after["badges"] if b not in (gs.get("badges") or [])]
    gs["badges"] = (gs.get("badges") or []) + new_badges
    _save_guest(g)
    forget()
    return {"key": key, "stars": stars, "best_stars": prog[key]["stars"], "best": prog[key]["best"], "score": score,
            "new_best": new_best, "streak": streak, "total_stars": after["stars"],
            "new_outfits": [o for o in after["outfits"] if o not in before["outfits"]],
            "new_cities": [x for x in after["cities"] if x not in before["cities"]],
            "new_badges": new_badges, "next_outfit": after["next_outfit"]}


def save_singer(changes):
    """Returns True when saved (problems are shown as a toast)."""
    if state.me():
        r = state.call("save_singer", changes)
        forget()
        return r is not None
    g = _guest()
    gs = g["singer"]
    if "low" in changes or "high" in changes:
        low, high = int(changes["low"]), int(changes["high"])
        if not (28 <= low < high <= 96) or high - low < 3:
            state.toast("That range doesn't look right. Try measuring it again.", "error")
            return False
        gs["low"], gs["high"] = low, high
    if "voice_preset" in changes:
        pre = rules.PRESETS.get(changes["voice_preset"])
        if pre:
            gs["low"], gs["high"] = pre[0], pre[1]
    if "outfit" in changes:
        stars = sum([(g["progress"].get(k) or {}).get("stars", 0) for k in content()["order"]])
        if changes["outfit"] not in rules.outfits_for(stars):
            state.toast("Pip hasn't unlocked that outfit yet.", "error")
            return False
        gs["outfit"] = changes["outfit"]
    if isinstance(changes.get("settings"), dict):
        gs["settings"] = rules.clean_settings(gs.get("settings"), changes["settings"])
    v = rules.voice_type(gs.get("low"), gs.get("high"))
    gs["voice"] = v["key"] if v else None
    _save_guest(g)
    forget()
    return True


def _days(sessions, n=14):
    per = {}
    for s in sessions:
        per[s.get("day")] = per.get(s.get("day"), 0) + float(s.get("seconds") or 0) / 60.0
    d = pp.PP()
    out = []
    for i in range(n - 1, -1, -1):
        day = str(d.dayBefore(pp.today(), i))
        out.append({"day": day, "minutes": round(per.get(day, 0), 1)})
    return out


def voice():
    """{singer, progress, summary, days} for the Voice page."""
    if state.me():
        return anvil.server.call("get_voice", pp.today())
    g = _guest()
    c = content()
    s = _guest_singer(g)
    return {"singer": s, "progress": g["progress"],
            "summary": rules.summary(g["progress"], s, g.get("sessions") or [], c["order"], c["region_levels"]),
            "days": _days(g.get("sessions") or [])}


def bring_guest_over():
    """After signing in or up: move this browser's guest trip into the account, then forget it here."""
    if not has_guest_trip():
        forget()
        return 0
    g = _guest()
    r = anvil.server.call("import_guest", {"progress": g["progress"], "singer": g["singer"]})
    if r and r.get("ok"):
        pp.store_del(GUEST_KEY)
    forget()
    return (r or {}).get("levels", 0)
