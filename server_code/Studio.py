"""The teacher's page: homework to sing at home, what the students' attempts look like, and the teacher's own songs.

A teacher has an account. A STUDENT NEEDS NONE (many are children): they open the link or type the code, give a first name
or a nickname, and get a random key that stays in their browser. The table keeps only a hash of that key. With it they can
see exactly the row their teacher sees, send one clip, and leave (which deletes everything they sent).

Who may read what, decided here and tested in tools/testing/test_server.py:
    the teacher who made it   the homework, its students' nicknames, attempts, problem notes and clips they chose to send
    a student (code + key)    their own row only, never other names or how many others there are
    anyone with the code      the exercise, the teacher's signature, note and date
    everybody else            nothing
No audio is involved unless a student presses "Send this clip" themselves (Studio keeps at most one per student, 60 days).
A teacher's own songs are private: only playable by the teacher and through that teacher's homework.
"""
import datetime as dt
import hashlib
import hmac
import re
import secrets

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import Content
from . import Lifetime
from . import common as C

LETTERS = "ABCDEFGHJKLMNPQRSTUVWXYZ23456789"[:31]
FREE = {"students": 3, "open": 2, "melodies": 1}
FULL = {"students": 40, "open": 60, "melodies": 60}
KEEP_ATTEMPTS = 40
CLIP_BYTES = 2000000
CLIP_DAYS = 60
KINDS = ("clean", "scoop", "drop", "low", "high", "drift", "other", "silent", "glide")

# key: (name, notes, kind, bpm, what it trains)
PATTERNS = {
    "five": ("Five-note scale", "d r m f s f m r d:2", "scale", 92, "even steps"),
    "arp": ("Triad", "d m s m d:2", "scale", 84, "clean jumps"),
    "octave": ("Octave arpeggio", "d m s d' s m d:2", "scale", 88, "crossing registers"),
    "thirds": ("Thirds", "d m r f m s f r d:2", "scale", 88, "hearing thirds"),
    "chrom": ("Half steps", "d di r ri m ri r di d:2", "scale", 84, "small intervals"),
    "long": ("One long note", "d:6", "hold", 66, "steady breath"),
    "slide": ("Siren", "d>s:3 s>d:3", "slide", 64, "a smooth glide"),
    "echo": ("Echo from memory", "d r m s m:2 d:2", "echo", 88, "musical memory"),
}
TEMPOS = {"slow": 0.8, "normal": 1.0, "fast": 1.2}


def limits(user):
    return FULL if Lifetime.unlocked(user) else FREE


def _hash(token):
    return hashlib.sha256(str(token or "").encode("utf-8")).hexdigest()


def _hw(row_id, me):
    """The teacher's own homework, or None (someone else's looks the same as one that doesn't exist)."""
    row = C.row_by_id(app_tables.homework, row_id)
    return row if row is not None and row["teacher"] == me else None


def _by_code(code):
    code = "".join(c for c in str(code or "").upper() if c.isalnum())[:12]
    return app_tables.homework.get(code=code) if len(code) == 8 else None


def _student(row, token):
    if row is None or not isinstance(token, str) or len(token) < 20:
        return None
    want = _hash(token)
    for s in app_tables.homework_students.search(homework=row, token_hash=want):
        if hmac.compare_digest(s["token_hash"], want):
            return s
    return None


def _date(value):
    try:
        return dt.date.fromisoformat(str(value)[:10]).isoformat() if value else None
    except ValueError:
        return None


# ------------------------------------------------------------------------------------------ what is sung
def _int(value, low, high, default=None):
    try:
        return max(low, min(high, int(value)))
    except (TypeError, ValueError):
        return default


def _spec(data, me):
    """The exercise the teacher chose, checked. Returns (spec, None) or (None, what is wrong)."""
    kind = str(data.get("kind") or "")
    exact, tempo = bool(data.get("exact")), data.get("tempo") if data.get("tempo") in TEMPOS else "normal"
    if kind in PATTERNS:
        low, high = _int(data.get("low"), 36, 88), _int(data.get("high"), 36, 88)
        lo, hi = Content.rel_range([{"notes": Content.parse(PATTERNS[kind][1])}])
        if low is None or high is None:
            return None, "Choose the lowest and the highest note."
        if high - low < hi - lo:
            return None, "%s needs a range of at least %d half steps. Move the highest note up." % (PATTERNS[kind][0], hi - lo)
        return {"kind": kind, "low": low, "high": high, "exact": exact, "tempo": tempo}, None
    if kind.startswith("song:") and kind[5:] in Content.SONGS or kind.startswith("harm:") and kind[5:] in Content.HARMONY:
        return {"kind": kind, "exact": False, "tempo": tempo}, None
    if kind.startswith("mel:"):
        m = C.row_by_id(app_tables.melodies, kind[4:])
        if m is None or m["teacher"] != me:
            return None, "That song isn't in your studio any more."
        return {"kind": "mel", "melody": m.get_id(), "title": m["title"], "bpm": m["bpm"], "notes": m["notes"], "exact": False,
                "tempo": tempo}, None
    return None, "Choose what to sing."


def _keys(spec):
    lo, hi = Content.rel_range([{"notes": Content.parse(PATTERNS[spec["kind"]][1])}])
    first, last = spec["low"] - lo, spec["high"] - hi
    step = 1 if last - first < 12 else 2
    return list(range(first, last + 1, step))[:16]


def what(spec):
    """One line that says what is sung ("Five-note scale, 8 keys")."""
    k = (spec or {}).get("kind") or ""
    if k in PATTERNS:
        n = len(_keys(spec))
        return "%s, %d key%s" % (PATTERNS[k][0], n, "" if n == 1 else "s")
    if k.startswith("song:"):
        return Content.SONGS[k[5:]]["title"]
    if k.startswith("harm:"):
        return Content.SONGS[k[5:]]["title"] + ", second voice"
    if k == "mel":
        return spec.get("title") or "A song"
    return "This song was deleted"


def level_of(spec, key):
    """The playable level for the stage (same shape as Content's levels)."""
    k, speed = spec.get("kind") or "", TEMPOS.get(spec.get("tempo"), 1.0)
    if k in PATTERNS:
        name, notes, kind, bpm, _why = PATTERNS[k]
        dos, base, steps = _keys(spec), Content.parse(notes), []
        for i, d in enumerate(dos):
            up = d - dos[0]
            st = {"kind": kind, "title": "%s, key %d of %d" % (name, i + 1, len(dos)), "bpm": bpm * speed, "exact": spec.get("exact"),
                  "notes": [[None if n[0] is None else n[0] + up, n[1], "", None if n[3] is None else n[3] + up] for n in base]}
            if i and kind != "echo":
                st["listen"] = False
            steps.append(st)
        out = {"title": name, "steps": steps, "do": dos[0]}
    elif k.startswith("song:") or k.startswith("harm:"):
        lv = Content.song_level(k[5:]) if k.startswith("song:") else Content.harmony_level(k[5:])
        out = {"title": lv["title"], "steps": [dict(s, bpm=s["bpm"] * speed) if s.get("bpm") else s for s in lv["steps"]]}
    elif k == "mel":
        out = {"title": spec["title"], "steps": [{"kind": "song", "title": spec["title"], "bpm": spec["bpm"] * speed, "notes": spec["notes"]}]}
    else:
        return None
    lo, hi = Content.rel_range(out["steps"])
    out.update(key=key, region="", n=0, boss=False, tip="", rmin=lo, rmax=hi)
    return out


# ------------------------------------------------------------------------------------------ the teacher
def _attempts(student):
    return list(app_tables.homework_attempts.search(tables.order_by("when", ascending=False), student=student))


def _row(s, detail=True):
    """One student the way the teacher sees them. The student gets this same dict about themselves."""
    tries = _attempts(s)
    best = max([a["score"] or 0 for a in tries] or [0])
    notes: dict = {}
    for a in tries[:5]:  # the five latest attempts say where they are now
        for p in a["notes"] or []:
            n = notes.setdefault(p["m"], {"m": p["m"], "n": 0, "good": 0, "kinds": {}})
            n["n"] += p["n"]
            n["good"] += p["good"]
            if p.get("kind"):
                n["kinds"][p["kind"]] = n["kinds"].get(p["kind"], 0) + p["n"] - p["good"]
    out = []
    for n in notes.values():
        kinds = n.pop("kinds")
        n["kind"] = max(kinds, key=lambda k: kinds[k]) if kinds else ""
        out.append(n)
    out.sort(key=lambda n: n["m"])
    return {"id": s.get_id(), "name": s["nickname"], "joined": C.iso(s["joined"]), "tries": len(tries), "best": best,
            "last": tries[0]["day"] if tries else None, "notes": out, "clip": bool(s["clip_at"]), "clip_at": C.iso(s["clip_at"]),
            "attempts": [{"day": a["day"], "score": a["score"] or 0, "hit": a["hit"] or 0, "total": a["total"] or 0,
                          "seconds": a["seconds"] or 0} for a in tries[:12]] if detail else []}


def _brief(h):
    return {"id": h.get_id(), "code": h["code"], "title": h["title"], "what": what(h["spec"]), "due": h["due"], "tries": h["tries"],
            "note": h["note"] or "", "teacher": h["signature"], "closed": bool(h["closed"]), "created": C.iso(h["created"])}


def _open(me):
    return [h for h in app_tables.homework.search(teacher=me) if not h["closed"]]


@anvil.server.callable(require_user=True)
def studio_home():
    """The teacher's page: their homework (newest first) and songs, and how many the free studio holds."""
    me = C.require_user()
    purge()
    rows = []
    for h in app_tables.homework.search(tables.order_by("created", ascending=False), teacher=me):
        b = _brief(h)
        kids = list(app_tables.homework_students.search(homework=h))
        b["students"] = len(kids)
        b["done"] = len([1 for s in kids if len(app_tables.homework_attempts.search(student=s)) >= (h["tries"] or 1)])
        rows.append(b)
    mel = [_melody(m) for m in app_tables.melodies.search(tables.order_by("created", ascending=False), teacher=me)]
    last = rows[0]["teacher"] if rows else ((me["display_name"] or "") if "@" not in (me["display_name"] or "") else "")
    return {"homework": rows, "melodies": mel, "limits": limits(me), "free": FREE, "full": FULL, "signature": last,
            "patterns": [{"key": k, "name": v[0], "why": v[4]} for k, v in PATTERNS.items()]}


@anvil.server.callable(require_user=True)
@tables.in_transaction
def studio_save_homework(data):
    """Make a homework (no id) or change its title, note, date and number of tries (id). The exercise itself is fixed once
    it exists, so attempts stay comparable: "Use again" makes a new one."""
    me = C.require_user()
    if not isinstance(data, dict):
        return C.fail("Nothing to save.")
    note, due, tries = C.text(data.get("note"), 400, True), _date(data.get("due")), _int(data.get("tries"), 1, 30, 5)
    title, sign = C.text(data.get("title"), 60), C.text(data.get("teacher"), 40)
    if len(sign) < 2 or "@" in sign:
        return C.fail("Type the name your students know you by (not an email address).")
    if data.get("id"):
        h = _hw(data["id"], me)
        if h is None:
            return C.fail("That homework isn't there any more.")
        h.update(title=title or what(h["spec"]), note=note, due=due, tries=tries, signature=sign)
        return C.ok(id=h.get_id(), code=h["code"])
    spec, wrong = _spec(data, me)
    if spec is None:
        return C.fail(wrong)
    top = limits(me)["open"]
    if len(_open(me)) >= top:
        return C.fail("You have %d open homework%s, the most this studio holds. Close one first." % (top, "" if top == 1 else "s"))
    code = "".join(secrets.choice(LETTERS) for _ in range(8))
    h = app_tables.homework.add_row(teacher=me, code=code, title=title or what(spec), note=note, spec=spec, due=due, tries=tries,
                                    signature=sign, closed=False, created=C.now())
    return C.ok(id=h.get_id(), code=code)


@anvil.server.callable(require_user=True)
def studio_homework(homework_id):
    """One homework with its students, for the teacher who made it."""
    me = C.require_user()
    h = _hw(homework_id, me)
    if h is None:
        return C.fail("That homework isn't there any more.")
    purge()
    rows = [_row(s) for s in app_tables.homework_students.search(tables.order_by("joined"), homework=h)]
    out = _brief(h)
    out.update(students=rows, places=limits(me)["students"], spec={k: v for k, v in h["spec"].items() if k != "notes"})
    return C.ok(homework=out)


@anvil.server.callable(require_user=True)
def studio_close(homework_id, closed):
    """Closed: nobody can join or send attempts, everything stays readable."""
    me = C.require_user()
    h = _hw(homework_id, me)
    if h is None:
        return C.fail("That homework isn't there any more.")
    if not closed and len(_open(me)) >= limits(me)["open"]:
        return C.fail("Close another homework first: this studio holds %d open at a time." % limits(me)["open"])
    h["closed"] = bool(closed)
    return C.ok()


def _drop_student(s):
    for a in app_tables.homework_attempts.search(student=s):
        a.delete()
    s.delete()


def _drop_homework(h):
    for s in list(app_tables.homework_students.search(homework=h)):
        _drop_student(s)
    h.delete()


@anvil.server.callable(require_user=True)
@tables.in_transaction
def studio_delete(homework_id):
    """The homework and everything the students sent for it."""
    h = _hw(homework_id, C.require_user())
    if h is None:
        return C.fail("That homework isn't there any more.")
    _drop_homework(h)
    return C.ok()


def _my_student(student_id, me):
    s = C.row_by_id(app_tables.homework_students, student_id)
    return s if s is not None and s["homework"] is not None and s["homework"]["teacher"] == me else None


@anvil.server.callable(require_user=True)
@tables.in_transaction
def studio_remove_student(student_id):
    s = _my_student(student_id, C.require_user())
    if s is None:
        return C.fail("That student isn't there any more.")
    _drop_student(s)
    return C.ok()


@anvil.server.callable(require_user=True)
def studio_clip(student_id):
    """The one clip a student chose to send (media), for their teacher only."""
    s = _my_student(student_id, C.require_user())
    if s is None or s["clip"] is None:
        return None
    return s["clip"]


@anvil.server.callable(require_user=True)
def studio_level(key):
    """The teacher tries out their own homework ("try:<id>") or song ("mel:<id>")."""
    me = C.require_user()
    key = str(key or "")
    if key.startswith("try:"):
        h = _hw(key[4:], me)
        return level_of(h["spec"], key) if h is not None else None
    m = C.row_by_id(app_tables.melodies, key[4:]) if key.startswith("mel:") else None
    if m is None or m["teacher"] != me:
        return None
    return level_of({"kind": "mel", "title": m["title"], "bpm": m["bpm"], "notes": m["notes"]}, key)


# ------------------------------------------------------------------------------------------ the student (no account)
@anvil.server.callable
def homework_peek(code):
    """Before joining: what is asked and by whom. Nothing about other students."""
    if C.rate_limited("hw_peek", 40, 600):
        return C.fail("Too many tries. Wait ten minutes.")
    h = _by_code(code)
    if h is None:
        return C.fail("No homework has this code. Check it with your teacher.")
    b = _brief(h)
    for k in ("id", "created"):
        b.pop(k)
    return C.ok(homework=b)


@anvil.server.callable
@tables.in_transaction
def homework_join(code, nickname):
    """A first name or nickname, nothing else. Returns the key this browser keeps."""
    if C.rate_limited("hw_join", 12, 3600):
        return C.fail("Too many tries. Wait an hour.")
    h = _by_code(code)
    if h is None or h["closed"] or not (h["spec"] or {}).get("kind"):
        return C.fail("This homework is closed. Ask your teacher for a new one.")
    name = C.text(nickname, 24)
    if len(name) < 1:
        return C.fail("Type a first name or a nickname.")
    if "@" in name or sum(ch.isdigit() for ch in name) > 4 or "://" in name:
        return C.fail("Just a first name or a nickname, please. No email address or phone number.")
    kids = [s["nickname"] for s in app_tables.homework_students.search(homework=h)]
    if len(kids) >= limits(h["teacher"])["students"]:
        return C.fail("This homework is full. Tell your teacher, so they can make room.")
    shown, n = name, 2
    while shown.lower() in [k.lower() for k in kids]:   # two Sams: the teacher sees "Sam (2)"; the student isn't told
        shown, n = "%s (%d)" % (name, n), n + 1
    token = secrets.token_urlsafe(24)
    app_tables.homework_students.add_row(homework=h, nickname=shown, token_hash=_hash(token), joined=C.now(), clip=None, clip_at=None)
    return C.ok(token=token)


@anvil.server.callable
def homework_mine(code, token):
    """The student's own page: the homework, the level to sing, and the exact row the teacher sees about them."""
    h = _by_code(code)
    s = _student(h, token)
    if s is None:
        return C.fail("You aren't on this homework any more.")
    b = _brief(h)
    b.pop("id")
    row = _row(s)
    row.pop("id")
    row["name"] = re.sub(r" \(\d+\)$", "", row["name"])   # two Sams: that number is only for the teacher
    return C.ok(homework=b, mine=row, level=level_of(h["spec"], "hw:" + h["code"]))


def _clean_notes(notes):
    out = []
    for p in (notes if isinstance(notes, list) else [])[:60]:
        try:
            m, n, good = int(p["m"]), int(p["n"]), int(p["good"])
        except (TypeError, ValueError, KeyError):
            continue
        if 20 <= m <= 110 and 0 < n <= 500 and 0 <= good <= n:
            out.append({"m": m, "n": n, "good": good, "kind": p.get("kind") if p.get("kind") in KINDS else ""})
    return out


@anvil.server.callable
@tables.in_transaction
def homework_attempt(code, token, result):
    """One attempt: the score, notes hit and problem notes the browser worked out. Never audio."""
    h = _by_code(code)
    s = _student(h, token)
    if s is None:
        return C.fail("You aren't on this homework any more.")
    if h["closed"]:
        return C.fail("Your teacher has closed this homework, so this attempt wasn't added.")
    if not isinstance(result, dict) or C.rate_limited("hw_try", 60, 3600):
        return C.fail("That attempt wasn't added. Try again later.")
    try:
        score, seconds = max(0.0, min(1.0, float(result.get("score") or 0))), max(0.0, min(1800.0, float(result.get("seconds") or 0)))
    except (TypeError, ValueError):
        return C.fail("That result doesn't look right.")
    notes = _clean_notes(result.get("notes"))
    day = _date(result.get("day")) or C.now().date().isoformat()
    if abs((dt.date.fromisoformat(day) - C.now().date()).days) > 1:
        day = C.now().date().isoformat()
    app_tables.homework_attempts.add_row(student=s, when=C.now(), day=day, score=round(score, 3), seconds=seconds, notes=notes,
                                         hit=sum(p["good"] for p in notes), total=sum(p["n"] for p in notes))
    for old in _attempts(s)[KEEP_ATTEMPTS:]:
        old.delete()
    return C.ok(tries=len(_attempts(s)))


def wav_seconds(media, limit):
    """Length of a small mono WAV we made ourselves, or None if it is anything else."""
    try:
        if media is None or media.length > limit:
            return None
        b = media.get_bytes()
        if b[:4] != b"RIFF" or b[8:16] != b"WAVEfmt " or b[36:40] != b"data" or int.from_bytes(b[22:24], "little") != 1:
            return None
        rate = int.from_bytes(b[24:28], "little")
        return (len(b) - 44) / 2.0 / rate if 8000 <= rate <= 48000 else None
    except Exception as e:
        print("not a usable recording: %r" % (e,))
        return None


def clean_wav(media, name):
    """The same samples under our own name and type (nothing of the sender's file name or type is kept)."""
    import anvil
    return anvil.BlobMedia("audio/wav", media.get_bytes(), name=name)


@anvil.server.callable
def homework_clip(code, token, media):
    """The student chose to send one clip (it replaces an earlier one)."""
    h = _by_code(code)
    s = _student(h, token)
    if s is None or h["closed"]:
        return C.fail("This homework is closed, so the clip wasn't sent.")
    if C.rate_limited("hw_clip", 10, 3600):
        return C.fail("That's a lot of clips. Try again in an hour.")
    secs = wav_seconds(media, CLIP_BYTES)
    if secs is None or secs > 62:
        return C.fail("That clip can't be sent (one minute at most).")
    s.update(clip=clean_wav(media, "clip.wav"), clip_at=C.now())
    return C.ok()


@anvil.server.callable
def homework_clip_delete(code, token):
    s = _student(_by_code(code), token)
    if s is None:
        return C.fail("You aren't on this homework any more.")
    s.update(clip=None, clip_at=None)
    return C.ok()


@anvil.server.callable
@tables.in_transaction
def homework_leave(code, token):
    """Leave: the nickname, every attempt and the clip are deleted."""
    s = _student(_by_code(code), token)
    if s is not None:
        _drop_student(s)
    return C.ok()


# ------------------------------------------------------------------------------------------ the teacher's own songs
def _melody(m, notes=False):
    d = {"id": m.get_id(), "title": m["title"], "bpm": m["bpm"], "count": len([n for n in m["notes"] if n[0] is not None]),
         "created": C.iso(m["created"])}
    if notes:
        d["notes"] = m["notes"]
    return d


def clean_melody(notes):
    """[[rel | None, beats, lyric, None], ...] with every value checked. None = not a melody."""
    out, beats = [], 0.0
    if not isinstance(notes, list) or not 2 <= len(notes) <= 240:
        return None
    for n in notes:
        try:
            rel = None if n[0] is None else int(n[0])
            b = round(float(n[1]), 3)
        except (TypeError, ValueError, IndexError, KeyError):
            return None
        if (rel is not None and not -30 <= rel <= 30) or not 0.1 <= b <= 16:
            return None
        beats += b
        out.append([rel, b, C.text(n[2] if len(n) > 2 else "", 16), None])
    rels = [n[0] for n in out if n[0] is not None]
    return out if len(rels) >= 2 and max(rels) - min(rels) <= 29 and beats <= 400 else None


@anvil.server.callable(require_user=True)
@tables.in_transaction
def melody_save(data):
    """A teacher's own song. It must be theirs to use: they tick that every time a song is added, and the time is kept."""
    me = C.require_user()
    if not isinstance(data, dict):
        return C.fail("Nothing to save.")
    title, bpm, notes = C.text(data.get("title"), 60), _int(data.get("bpm"), 40, 200, 90), clean_melody(data.get("notes"))
    if not title:
        return C.fail("Give the song a title.")
    if notes is None:
        return C.fail("The song needs 2 to 240 notes inside two and a half octaves.")
    if sum(n[1] for n in notes) * 60.0 / bpm > 150:
        return C.fail("Songs can be two and a half minutes long. Cut it, or raise the tempo.")
    if data.get("id"):
        m = C.row_by_id(app_tables.melodies, data["id"])
        if m is None or m["teacher"] != me:
            return C.fail("That song isn't in your studio any more.")
        m.update(title=title, bpm=bpm, notes=notes)
        return C.ok(id=m.get_id())
    if data.get("rights") is not True:
        return C.fail("Tick that you may use this song first.")
    top = limits(me)["melodies"]
    if len(app_tables.melodies.search(teacher=me)) >= top:
        return C.fail("Your studio holds %d song%s. Delete one first." % (top, "" if top == 1 else "s"))
    m = app_tables.melodies.add_row(teacher=me, title=title, bpm=bpm, notes=notes, rights_at=C.now(), created=C.now())
    return C.ok(id=m.get_id())


@anvil.server.callable(require_user=True)
def melody_get(melody_id):
    m = C.row_by_id(app_tables.melodies, melody_id)
    if m is None or m["teacher"] != C.require_user():
        return C.fail("That song isn't in your studio any more.")
    return C.ok(melody=_melody(m, True))


@anvil.server.callable(require_user=True)
@tables.in_transaction
def melody_delete(melody_id):
    """Deleted means gone: homework that used it is closed and loses its notes too (the attempts stay)."""
    me = C.require_user()
    m = C.row_by_id(app_tables.melodies, melody_id)
    if m is None or m["teacher"] != me:
        return C.fail("That song isn't in your studio any more.")
    for h in app_tables.homework.search(teacher=me):
        if (h["spec"] or {}).get("melody") == melody_id:
            h.update(spec={}, closed=True)
    m.delete()
    return C.ok()


def purge():
    """Clips go 60 days after they were sent (called when a studio page opens)."""
    old = C.now() - dt.timedelta(days=CLIP_DAYS)
    for s in app_tables.homework_students.search():
        if s["clip_at"] is not None and s["clip_at"] < old:
            s.update(clip=None, clip_at=None)
