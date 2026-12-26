"""A student's homework in this browser. No account: joining gives a random key, kept here under the homework's code.

    code_of(text)            "abcd-efgh" or a whole link -> "ABCDEFGH"
    joined(code)             this browser is on that homework
    peek(code)               what is asked, before joining (None + a toast when the code is wrong)
    join(code, nickname)     True when it worked
    mine(code)               {"homework", "mine", "level"}: the same row the teacher sees about this student
    level(code)              the level for the stage
    send(code, result, st)   one attempt: score, notes hit, problem notes (worked out here; never audio)
    send_clip / delete_clip  the one recording a student may choose to send
    leave(code)              deletes everything that was sent
"""
import json

import anvil.js
import anvil.server
from anvil.js import window

from . import pp, state

_c: dict = {"level": {}}

KIND_WORDS = {"scoop": "slides up into it", "drop": "slides down into it", "low": "stays low", "high": "stays high",
              "drift": "sinks at the end", "other": "sings another note", "silent": "not heard"}


def code_of(text):
    t = (text or "").split("homework/")[-1].split("/")[0].upper()
    return "".join([ch for ch in t if ch.isalnum()])[:12]


def _keys():
    k = pp.store_get("homework")
    return k if isinstance(k, dict) else {}


def _key(code):
    return _keys().get(code_of(code))


def joined(code):
    return bool(_key(code))


def codes():
    return sorted(_keys())


def _forget(code):
    k = _keys()
    k.pop(code_of(code), None)
    pp.store_set("homework", k)
    _c["level"].pop(code_of(code), None)


def peek(code):
    r = anvil.server.call("homework_peek", code_of(code))
    return r


def join(code, nickname):
    r = state.call("homework_join", code_of(code), nickname)
    if not r:
        return False
    k = _keys()
    k[code_of(code)] = r["token"]
    pp.store_set("homework", k)
    return True


def mine(code):
    """None when this browser isn't on the homework (left, removed by the teacher, or it was deleted)."""
    if not joined(code):
        return None
    r = anvil.server.call("homework_mine", code_of(code), _key(code))
    if not r.get("ok"):
        _forget(code)
        return None
    _c["level"][code_of(code)] = r["level"]
    return r


def level(code):
    c = code_of(code)
    if c not in _c["level"]:
        mine(c)
    lv = _c["level"].get(c)
    return dict(lv) if lv else None


def send(code, result, settings):
    notes = json.loads(str(window.PP.line.problemsJson(json.dumps(result.get("lines") or []), pp.js(
        {"fold": settings.get("fold", True), "tol": settings.get("tol", 60) / 100.0}))))
    return state.call("homework_attempt", code_of(code), _key(code),
                      {"score": result.get("score", 0), "seconds": result.get("sung", 0), "notes": notes, "day": pp.today()})


def send_clip(code, blob):
    return state.call("homework_clip", code_of(code), _key(code), anvil.js.to_media(blob)) is not None


def delete_clip(code):
    return state.call("homework_clip_delete", code_of(code), _key(code)) is not None


def leave(code):
    r = state.call("homework_leave", code_of(code), _key(code))
    if r:
        _forget(code)
    return r is not None


def note_lines(notes, limit=6):
    """["E4: 2 of 6, often stays low", ...] for the notes that need work, worst first."""
    bad = [n for n in notes if n["good"] < n["n"]]
    bad.sort(key=lambda n: (n["good"] / float(n["n"]), -n["n"]))
    out = []
    for n in bad[:limit]:
        why = KIND_WORDS.get(n.get("kind") or "")
        out.append("%s: %d of %d%s" % (pp.letter(n["m"]), n["good"], n["n"], (", often " + why if why != "not heard" else ", often not heard") if why else ""))
    return out
