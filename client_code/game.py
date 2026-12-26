"""The trip as the pages see it, the same for guests and accounts.

Guests keep everything in this browser (localStorage "powerpipes.guest": progress, singer, sessions) and play by the
same rules.py the server uses; signed-in singers read and write through server_code/Game.py. When a guest signs up,
auth.py calls bring_guest_over() and the local trip moves into the account.

    content()                 the trip, cities, songs (one JSON string from the server, kept in this browser by version)
    trip()                    {"singer", "progress", "stars"} (cached until something changes)
    status(key)               "done" | "open" | "locked" for a stop
    next_stop()               the first open stop without a star (or the last stop)
    level(key)                a playable level with "do" set for this singer's range
                              (also "duo:<song>:<tune|second>", "harm:<song>", "slide:<semitones>:<step|glide>", "mel:<id>", "try:<homework id>", "hw:<code>")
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
    return isinstance(g, dict) and bool(g.get("progress") or (g.get("singer") or {}).get("low") or (g.get("singer") or {}).get("last_day"))


def _guest_singer(g):
    s = dict(g["singer"])
    s["settings"] = rules.clean_settings(s.get("settings"), {})
    s["settings"]["cover"] = (g["singer"].get("settings") or {}).get("cover")
    s["streak"] = rules.streak_now(s.get("last_day"), s.get("streak") or 0, pp.today(), s["settings"]["cover"])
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
    elif key.startswith("slide:"):
        lv = slide_level(key)
    elif key.startswith("mel:") or key.startswith("try:"):  # a teacher trying out their own song or homework
        lv = anvil.server.call("studio_level", key)
    elif key.startswith("duo:"):
        lv = duo_level(key)
    elif key.startswith("hw:"):
        from . import homework
        lv = homework.level(key[3:])
    else:
        lv = anvil.server.call("get_level", key, pp.today())
    if lv is None:
        return None
    s = singer()
    low, high = s.get("low") or 55, s.get("high") or 74
    if not lv.get("do"):  # homework exercises come in the teacher's own keys
        lv["do"] = rules.do_for(lv["rmin"], lv["rmax"], low, high)
    lv["high"] = high
    lv["scene"] = lv.get("region") or ("hw" if key.startswith("song:") else "ny")
    return lv


# ------------------------------------------------------------------------------------------ practice that isn't scored
INTERVALS = [(2, "One step", "do, re"), (4, "A third", "do, mi"), (7, "A fifth", "do, so"), (12, "An octave", "do, high do")]


def is_practice(key):
    """Levels that never touch stars, streaks or the trip."""
    return key.split(":")[0] in ("slide", "mel", "try", "hw", "duo")


def set_job(key, **more):
    """What the play page should do besides playing "key" (record it, sing over a friend's part). Lost on a reload, on purpose:
    then nothing is recorded."""
    more["key"] = key
    _G["job"] = more
    return more


def job(key):
    j = _G.get("job") or {}
    return j if j.get("key") == key else {}


def any_job():
    return _G.get("job") or {}


def duo_level(key):
    """One part of a duet: "duo:<song>:tune" or "duo:<song>:second". Both parts share one key, so they fit together."""
    parts = key.split(":")
    if len(parts) != 3 or not song(parts[1]):
        return None
    second = parts[2] == "second"
    both = anvil.server.call("get_level", "harm:" + parts[1]) if song(parts[1]).get("harmony") else None
    lv = both if second else anvil.server.call("get_level", "song:" + parts[1])
    if lv is None:
        return None
    lv = dict(lv)
    lv.update(key=key, steps=lv["steps"][-1:], title=song(parts[1])["title"] + (", second voice" if second else ", the tune"))
    if both:   # room for the lower and the upper voice
        rels = [n[0] for n in both["steps"][-1]["notes"] + both["steps"][-1]["tune"] if n[0] is not None]
        lv["rmin"], lv["rmax"] = min(rels), max(rels)
    j = job(key)
    if j.get("do"):
        lv["do"] = j["do"]
    return lv


def duo_tune(lv, lead):
    """The organ's tune on the recording's clock: [{"m", "t0", "t1"}], and the length in seconds."""
    st, out = lv["steps"][-1], []
    spb, t = 60.0 / st["bpm"], float(lead)
    for n in st.get("tune") or st["notes"]:
        if n[0] is not None:
            out.append({"m": lv["do"] + n[0], "t0": t, "t1": t + n[1] * spb})
        t += n[1] * spb
    return out, t + 0.7


def slide_level(key):
    """"See the slide": the same two notes sung clean, or joined by a smooth glide."""
    parts = key.split(":")
    semis = int(parts[1]) if len(parts) > 1 and parts[1].isdigit() else 7
    glide = len(parts) > 2 and parts[2] == "glide"
    name = [i[1] for i in INTERVALS if i[0] == semis]
    if not name:
        return None
    if glide:
        notes = [[0, 1, "", None], [0, 2, "", semis], [semis, 1.5, "", None], [None, 1, "", None],
                 [semis, 1, "", None], [semis, 2, "", 0], [0, 1.5, "", None]]
        steps = [{"kind": "slide", "title": "Glide slowly", "bpm": 66, "notes": notes}]
    else:
        notes = [[0, 2, "", None], [semis, 2, "", None], [0, 2, "", None], [semis, 2, "", None], [0, 2, "", None]]
        steps = [{"kind": "scale", "title": "Land on it", "bpm": 72, "notes": notes}]
    return {"key": key, "title": name[0] + (", glided" if glide else ", clean"), "region": "", "boss": False, "tip": "",
            "steps": steps, "rmin": 0, "rmax": semis}


def rest_stop(seconds):
    """Stopping for a rest: today counts, tomorrow is covered. Stars and bests stay as they are."""
    if state.me():
        r = state.call("rest_stop", seconds, pp.today())
        forget()
        return r is not None
    g = _guest()
    gs, today = g["singer"], pp.today()
    st = dict(gs.get("settings") or {})
    streak = rules.streak_after(gs.get("last_day"), gs.get("streak") or 0, today, st.get("cover"))
    st["cover"] = rules.cover_day(today)
    gs["streak"], gs["last_day"], gs["settings"] = streak, today, st
    gs["best_streak"] = max(streak, gs.get("best_streak") or 0)
    gs["minutes"] = round((gs.get("minutes") or 0) + float(seconds or 0) / 60.0, 2)
    _save_guest(g)
    forget()
    return True


def remember_line(lv, result):
    """The last sung lines, for Practice, "See the slide"."""
    if result.get("lines"):
        _G["line"] = {"title": lv.get("title") or "", "do": lv.get("do") or 60, "lines": result["lines"]}


def last_line():
    return _G.get("line")


def warmed_today():
    return pp.store_get("warm_day") == pp.today()


def finish(key, result):
    """result = the stage's {score, seconds, breath, steps}. Returns the Results dict (same shape for guests)."""
    if key == "warmup":
        pp.store_set("warm_day", pp.today())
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
    streak = rules.streak_after(gs.get("last_day"), gs.get("streak") or 0, today, (gs.get("settings") or {}).get("cover"))
    gs["streak"], gs["last_day"] = streak, today
    gs["best_streak"] = max(streak, gs.get("best_streak") or 0)
    gs["minutes"] = round((gs.get("minutes") or 0) + float(result.get("seconds") or 0) / 60.0, 2)
    gs["breath"] = max(gs.get("breath") or 0, float(result.get("breath") or 0))
    kind = "song" if key.startswith("song:") or key.startswith("harm:") else "warmup" if key == "warmup" else "trip"
    steps = [{"kind": st.get("kind"), "score": st.get("score")} for st in (result.get("steps") or [])
             if st.get("kind") in ("hold", "scale", "echo", "slide", "song", "harmony", "breath", "free")]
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
