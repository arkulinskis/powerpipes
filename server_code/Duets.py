"""Duet by link: one person sings a part and gets a link, a friend sings the other part over it.

This is the one place where singing leaves the device, and only after the singer pressed the button that says so.
    make      needs an account (so somebody answers for it); 5 open duets each; one part is at most 75 seconds
    listen    whoever has the link: a random key nobody can guess. There is no list and no search
    answer    no account needed; one answer; the friend's browser gets a key to take it back
    delete    the maker at any time (both parts go), the friend their own part, an admin from the Admin page
    end       after 14 days it stops playing at once and the audio is deleted (purge, on the next visit to the app)
Only the Songbook's public-domain songs. The server keeps two names people typed for this duet, never an email address.
"""
import datetime as dt
import hashlib
import hmac
import secrets

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import Content
from . import common as C
from .Studio import clean_wav, wav_seconds

DAYS = 14
MAX_OPEN = 5
MAX_BYTES = 2500000


def _hash(t):
    return hashlib.sha256(str(t or "").encode("utf-8")).hexdigest()


def _get(key):
    if not isinstance(key, str) or not 16 <= len(key) <= 60:
        return None
    d = app_tables.duets.get(key=key)
    return d if d is not None and d["expires"] > C.now() else None


def purge():
    for d in app_tables.duets.search():
        if d["expires"] <= C.now():
            d.delete()


def _name(value):
    n = C.text(value, 24)
    return None if not n or "@" in n or "://" in n else n


def _late(v):
    try:
        return max(-500, min(800, int(v)))
    except (TypeError, ValueError):
        return 0


def _view(d):
    u = C.me()
    s = Content.SONGS[d["song"]]
    return {"key": d["key"], "song": d["song"], "title": s["title"], "do": d["do"], "part": d["part"], "name": d["name"],
            "late": d["late"], "lead": d["lead"], "answered": d["answer_at"] is not None, "name2": d["name2"], "late2": d["late2"],
            "expires": C.iso(d["expires"]), "mine": u is not None and d["owner"] == u,
            "other": "tune" if d["part"] == "second" else ("second" if d["song"] in Content.HARMONY else "tune")}


@anvil.server.callable(require_user=True)
def duet_create(data, media):
    """The first part. data = {song, part: tune|second, do, name, late (ms), lead (s)}"""
    me = C.require_user()
    purge()
    data = data if isinstance(data, dict) else {}
    song, part = str(data.get("song") or ""), "second" if data.get("part") == "second" else "tune"
    if song not in Content.SONGS or (part == "second" and song not in Content.HARMONY):
        return C.fail("Duets use the songs in the Songbook.")
    name = _name(data.get("name"))
    if name is None:
        return C.fail("Type a first name or nickname for your friend to see (not an email address).")
    if len(app_tables.duets.search(owner=me)) >= MAX_OPEN:
        return C.fail("You have %d open duets. Delete one first." % MAX_OPEN)
    secs = wav_seconds(media, MAX_BYTES)
    if secs is None or not 2 <= secs <= 76:
        return C.fail("That recording can't be used. Sing the song once more.")
    try:
        do, lead = max(30, min(90, int(data["do"]))), max(0.0, min(8.0, float(data["lead"])))
    except (TypeError, ValueError, KeyError):
        return C.fail("That recording can't be used. Sing the song once more.")
    key = secrets.token_urlsafe(18)
    app_tables.duets.add_row(key=key, owner=me, song=song, part=part, do=do, name=name, late=_late(data.get("late")), lead=lead,
                             audio=clean_wav(media, "part-one.wav"), name2=None, late2=0, audio2=None, answer_at=None, answer_hash=None,
                             created=C.now(), expires=C.now() + dt.timedelta(days=DAYS))
    return C.ok(key=key)


@anvil.server.callable
def duet_open(key):
    """What the link shows. A wrong, deleted or finished link all get the same answer."""
    if C.rate_limited("duet_open", 80, 600):
        return C.fail("Too many tries. Wait ten minutes.")
    d = _get(key)
    if d is None:
        return C.fail("This duet has ended or was deleted.")
    return C.ok(duet=_view(d))


@anvil.server.callable
def duet_audio(key, which):
    """One part's sound (media) for whoever has the link."""
    d = _get(key)
    if d is None or C.rate_limited("duet_audio", 80, 600):
        return None
    return d["audio2"] if which == 2 else d["audio"]


@anvil.server.callable
@tables.in_transaction
def duet_answer(key, data, media):
    """The friend's part. Only the first answer is taken. Returns the key that lets this browser delete it."""
    if C.rate_limited("duet_answer", 10, 3600):
        return C.fail("Too many tries. Wait an hour.")
    d = _get(key)
    if d is None:
        return C.fail("This duet has ended or was deleted.")
    if d["answer_at"] is not None:
        return C.fail("Somebody has already sung the other part.")
    data = data if isinstance(data, dict) else {}
    name = _name(data.get("name"))
    if name is None:
        return C.fail("Type a first name or nickname (not an email address).")
    secs = wav_seconds(media, MAX_BYTES)
    if secs is None or not 2 <= secs <= 76:
        return C.fail("That recording can't be used. Sing the song once more.")
    token = secrets.token_urlsafe(18)
    d.update(name2=name, late2=_late(data.get("late")), audio2=clean_wav(media, "part-two.wav"), answer_at=C.now(), answer_hash=_hash(token))
    return C.ok(token=token, duet=_view(d))


@anvil.server.callable
@tables.in_transaction
def duet_take_back(key, token=None):
    """Remove the second part: the friend (with their key) or the maker."""
    d, u = _get(key), C.me()
    if d is None:
        return C.fail("This duet has ended or was deleted.")
    mine = isinstance(token, str) and d["answer_hash"] and hmac.compare_digest(d["answer_hash"], _hash(token))
    if not mine and not (u is not None and d["owner"] == u):
        return C.fail("Only the person who sang it, or the maker of the duet, can remove it.")
    d.update(name2=None, late2=0, audio2=None, answer_at=None, answer_hash=None)
    return C.ok()


@anvil.server.callable(require_user=True)
def duet_mine():
    me = C.require_user()
    purge()
    return [_view(d) for d in app_tables.duets.search(tables.order_by("created", ascending=False), owner=me)]


@anvil.server.callable(require_user=True)
def duet_delete(key):
    """The maker deletes the duet with both parts. Admins can too (a link somebody reported)."""
    me = C.require_user()
    key = str(key or "").strip().split("duet/")[-1].split("/")[0]
    d = app_tables.duets.get(key=key)
    if d is None or not (d["owner"] == me or C.is_admin(me)):
        return C.fail("This duet has ended or was deleted.")
    d.delete()
    return C.ok()
