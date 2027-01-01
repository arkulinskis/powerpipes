"""Server tests against the strict mock of Anvil (tools/testing/mock).

    python tools/testing/test_server.py          -> prints ALL OK, or the first failure

call(name, ...) runs a server function the way the browser does: by name, with require_user enforced,
and the reply must be JSON (a datetime or a row in a reply fails here, like it would break the page).
Add tests for every new server function: the happy path, bad input, and someone who isn't allowed.
"""
import datetime as dt
import importlib
import json
import os
import pathlib
import shutil
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
_tmp = pathlib.Path(tempfile.mkdtemp())
shutil.copytree(PROJECT / "server_code", _tmp / "app")
shutil.copy(PROJECT / "client_code" / "rules.py", _tmp / "app" / "rules.py")  # shared with the browser (Game.py imports it)
(_tmp / "app" / "__init__.py").write_text("")
os.environ["ANVIL_APP_YAML"] = str(PROJECT / "anvil.yaml")  # the mock's tables follow the app's own schema
sys.path[:0] = [str(HERE / "mock"), str(_tmp)]
import anvil.server  # noqa: E402
import anvil.users  # noqa: E402
import anvil.secrets  # noqa: E402
anvil.secrets.SECRETS["admin_emails"] = "admin@example.com"  # the App Secret, faked
from anvil.tables import app_tables as T  # noqa: E402

M = {p.stem: importlib.import_module("app." + p.stem) for p in sorted((PROJECT / "server_code").glob("*.py"))}
now = dt.datetime.now(dt.timezone.utc)


def call(name, *args):
    r = anvil.server.call(name, *args)
    json.dumps(r)  # strict: must be JSON-able
    return r


def as_user(row):
    anvil.users.CURRENT[0] = row
    anvil.server.session.use(row.get_id() if row is not None else None)


def denied(name, *args):
    try:
        call(name, *args)
    except anvil.server.PermissionDenied:
        return True
    return False


def ok(r, msg=""):
    assert isinstance(r, dict) and r.get("ok"), (msg, r)
    return r


def bad(r, msg=""):
    assert isinstance(r, dict) and r.get("ok") is False and r.get("error"), (msg, r)
    return r


def person(email, name=None, **kw):
    return T.users.add_row(email=email, enabled=True, signed_up=now, display_name=name, **kw)


# ---------------------------------------------------------------------------------- accounts
admin = person("admin@example.com", "The Admin")
ana = person("ana@example.com", "Ana")
bob = person("bob@example.com")

as_user(None)
assert call("get_me") is None
assert denied("update_profile", "X")
as_user(admin)
assert call("get_me")["is_admin"] is True, "ADMIN_EMAILS become admins on first sign-in"
as_user(ana)
me = call("get_me")
assert me["name"] == "Ana" and me["is_admin"] is False
assert ana["last_seen"] is not None
as_user(bob)
assert call("get_me")["name"] == "Bob", "a name comes from the email when none is set"
bad(call("update_profile", " x "))
assert ok(call("update_profile", "  Bob   Stone "))["me"]["name"] == "Bob Stone"

# ---------------------------------------------------------------------------------- feedback
as_user(None)
bad(call("submit_feedback", "bug", "hi"))
ok(call("submit_feedback", "bug", "The button is broken", "guest@example.com", {"page": "#home", "evil": "x" * 9999}))
fb = T.feedback.search()[0]
assert fb["name"] == "Guest" and fb["email"] == "guest@example.com" and "evil" not in fb["context"] and fb["status"] == "new"
for i in range(4):
    ok(call("submit_feedback", "idea", "Idea number %d" % i))
bad(call("submit_feedback", "idea", "One too many this hour"), "rate limit")
as_user(ana)
ok(call("submit_feedback", "nonsense-kind", "Signed-in feedback"))
assert T.feedback.get(message="Signed-in feedback")["kind"] == "other"
assert denied("list_feedback")
as_user(admin)
lst = call("list_feedback")
assert lst["counts"]["new"] == 6 and len(lst["items"]) == 6
fid = lst["items"][0]["id"]
ok(call("set_feedback_status", fid, "done", "Fixed it"))
assert call("list_feedback", "done")["items"][0]["note"] == "Fixed it"
bad(call("set_feedback_status", fid, "weird"))
bad(call("set_feedback_status", "nope", "done"))
ok(call("delete_feedback", fid))
assert len(call("list_feedback")["items"]) == 5

# ---------------------------------------------------------------------------------- admin
as_user(ana)
for fn, args in [("admin_overview", ()), ("list_users", ()), ("set_admin", (bob.get_id(), True)), ("demo_load", ()), ("demo_remove", ())]:
    assert denied(fn, *args), fn
as_user(admin)
ov = call("admin_overview")
assert ov["users"] == 3 and ov["admins"] == 1 and ov["feedback_new"] == 5
assert len(call("list_users")["users"]) == 3 and len(call("list_users", "bob")["users"]) == 1
ok(call("set_admin", bob.get_id(), True))
assert bob["is_admin"] is True
bad(call("set_admin", admin.get_id(), False), "can't remove your own admin")
ok(call("set_enabled", bob.get_id(), False))
assert bob["enabled"] is False
bad(call("set_enabled", admin.get_id(), False))
ok(call("set_enabled", bob.get_id(), True))
ok(call("set_admin", bob.get_id(), False))
assert bob["is_admin"] is False

# ---------------------------------------------------------------------------------- content (anyone)
Content = M["Content"]
as_user(None)
c = call("get_content")
data = json.loads(c["json"])
assert c["version"] == Content.CONTENT_VERSION and len(data["order"]) == 40 and len(data["regions"]) == 8
assert all(r["city"] and len(r["levels"]) == 5 for r in data["regions"]) and len(data["songs"]) == 13
assert call("get_content", Content.CONTENT_VERSION)["json"] is None, "the browser's copy is current: nothing resent"
for k in data["order"]:
    lv = Content.LEVELS[k]
    assert lv["steps"], k
    for st in lv["steps"]:
        for n in st.get("notes") or []:
            assert len(n) == 4 and n[1] > 0, (k, n)
lv = call("get_level", "song:anthem")
assert lv["title"] and lv["rmax"] > lv["rmin"] and lv["steps"][-1]["kind"] == "song"
w1, w2 = call("get_level", "warmup", "2026-12-11"), call("get_level", "warmup", "2026-12-12")
assert w1["steps"] and w1 == call("get_level", "warmup", "2026-12-11") and w1 != w2, "warm-up: same all day, new tomorrow"
assert call("get_level", "nope") is None and call("get_level", "song:nope") is None
for fn, args in [("get_trip", ()), ("get_voice", ()), ("save_singer", ({},)), ("finish_level", ("ny1", 1)),
                 ("import_guest", ({},)), ("admin_levels", ())]:
    assert denied(fn, *args), fn

# ---------------------------------------------------------------------------------- the trip
as_user(ana)
D0 = (now.date() - dt.timedelta(days=1)).isoformat()  # the server trusts the browser's date within a day
D1 = now.date().isoformat()
t = call("get_trip", D0)
assert t["stars"] == 0 and t["progress"] == {} and t["singer"]["settings"]["names"] == "solfege"
bad(call("finish_level", "ny2", 0.9, 60, 0, D0), "locked stop")
bad(call("finish_level", "zz9", 0.9), "unknown stop")
r = ok(call("finish_level", "ny1", 0.9, 120, 4.5, D0, [{"kind": "hold", "score": 0.9}, {"kind": "bogus", "score": 9}]))["result"]
assert r["stars"] == 3 and r["new_best"] and r["streak"] == 1 and "first" in r["new_badges"] and "perfect" in r["new_badges"]
r = ok(call("finish_level", "ny1", 0.3, 60, 0, D0))["result"]
assert r["stars"] == 0 and r["best_stars"] == 3 and not r["new_best"], "a worse go never lowers your best"
r = ok(call("finish_level", "ny2", 0.6, 60, 0, D1))["result"]
assert r["stars"] == 1 and r["streak"] == 2 and r["total_stars"] == 4
ok(call("finish_level", "ny3", 1.7, 60, 0, D1))  # score is clamped to 1
t = call("get_trip", "1999-01-01")  # a far-off browser date falls back to the server's
assert t["progress"]["ny3"]["best"] == 1.0 and t["singer"]["streak"] == 2
RU = importlib.import_module("app.rules")
assert RU.streak_after("2026-12-01", 5, "2026-12-04") == 1 and RU.streak_after("2026-12-03", 5, "2026-12-04") == 6
assert RU.streak_now("2026-12-01", 5, "2026-12-04") == 0 and RU.streak_after("2026-12-04", 5, "2026-12-04") == 5
ok(call("finish_level", "song:twinkle", 0.8, 90, 0, D1))
ok(call("finish_level", "warmup", 0.7, 180, 0, D1))
v = call("get_voice", D1)
assert v["summary"]["stars"] == 7 and v["summary"]["passed"] == 3 and len(v["days"]) == 14
assert any(sk["key"] == "pitch" and sk["value"] for sk in v["summary"]["skills"])
# singer settings
bad(call("save_singer", {"low": 60, "high": 61}))
bad(call("save_singer", {"low": "x", "high": 70}))
ok(call("save_singer", {"low": 48, "high": 67}))
assert call("get_trip")["singer"]["voice"] == "tenor"
bad(call("save_singer", {"outfit": "crown"}), "the crown needs 100 stars")
ok(call("save_singer", {"outfit": "bowtie"}))
ok(call("save_singer", {"settings": {"names": "letters", "tol": 999, "board": True, "evil": 1}}))
st = call("get_trip")["singer"]["settings"]
assert st["names"] == "letters" and st["tol"] == 70 and st["board"] is True and "evil" not in st
assert call("get_trip")["singer"]["outfit"] == "bowtie"
# a guest's trip comes along when they sign up
as_user(bob)
ok(call("import_guest", {"progress": {"ny1": {"stars": 3, "best": 0.95, "plays": 2}, "bad key": {"best": 1}, "ny2": "x"},
                         "singer": {"low": 50, "high": 70, "minutes": 5, "breath": 8, "last_day": D0, "streak": 2}}))
t = call("get_trip", D1)
assert list(t["progress"]) == ["ny1"] and t["progress"]["ny1"]["stars"] == 3 and t["singer"]["low"] == 50 and t["singer"]["streak"] == 2
bad(call("import_guest", "nope"))
# leaderboard: opt-in only, first name + initial
as_user(None)
board = call("get_board")
names = [row["name"] for row in board["rows"]]
assert any(n.startswith("Ana") for n in names), "Ana switched the leaderboard on"
assert not any(n.startswith("Bob") for n in names), "Bob didn't"
assert all("@" not in n for n in names) and len(board["rows"]) <= 8
assert board["rows"] == sorted(board["rows"], key=lambda x: (-x["stars"], -x["streak"], x["name"]))

# ---------------------------------------------------------------------------------- demo data
assert M["DemoData"].state() == "loaded", "demo loads on first visit (get_board)"
as_user(admin)
lv = call("admin_levels")
assert len(lv["rows"]) == 40 + 13 + 8 + 1 and [r for r in lv["rows"] if r["key"] == "ny1"][0]["plays"] == 2
assert [r for r in call("admin_levels", True)["rows"] if r["key"] == "ny1"][0]["plays"] > 2, "demo singers counted on request"
ov = call("admin_overview")
assert ov["singers"] == 2 and ov["plays"] == 6
ok(call("demo_remove"))
assert M["DemoData"].state() == "removed" and not T.singers.search(is_demo=True) and not T.users.search(is_demo=True)
assert call("get_trip")["stars"] == 0 and len(T.progress.search()) == 6, "removing demo data keeps real data"
as_user(None)
call("get_board")
assert M["DemoData"].state() == "removed", "removed demo data doesn't come back by itself"
as_user(admin)
ok(call("demo_load"))
n1 = len(T.sessions.search())
ok(call("demo_load"))
assert len(T.sessions.search()) == n1, "reloading replaces the demo instead of doubling it"

# ---------------------------------------------------------------------------------- the second voices: every note against its chord
Co = M["Content"]
for k, h in Co.HARMONY.items():
    tune, part, ch = Co.parse(Co.SONGS[k]["notes"]), Co.parse(h["notes"]), h["chords"].split()
    assert len(tune) == len(part) == len(ch), k
    for a, b, c in zip(tune, part, ch):
        assert a[1] == b[1], (k, "same rhythm")
        assert b[0] % 12 in Co.CHORDS[c], (k, b, c, "a note outside the chord")
        assert 3 <= abs(a[0] - b[0]) <= 9, (k, a, b, "too close to the tune, or too far")
    rels = [n[0] for n in part]
    assert max(rels) - min(rels) <= 14, (k, "fits a beginner's range")
    lv = call("get_level", "harm:" + k)
    assert [s["kind"] for s in lv["steps"]] == ["lesson", "scale", "harmony"] and lv["region"] == h["city"]
assert sum(n[1] for n in Co.parse(Co.SONGS["clementine"]["notes"])) == 24, "eight bars of three, pick-up included"

# ---------------------------------------------------------------------------------- the warm-up really is about five minutes
def seconds(st):
    if st["kind"] == "lesson":
        return 0
    if st["kind"] == "calm":
        return 1.1 + st["seconds"]
    if st["kind"] == "breath":
        return 5.9 + st["goal"]
    spb = 60 / st["bpm"]
    one = max(1.6, spb * 4) + sum(n[1] for n in st["notes"]) * spb + .7
    return 4.2 + one * (1 if st["kind"] == "song" or st.get("listen") is False else 2)


days = [sum(seconds(s) for s in call("get_level", "warmup", "2026-12-%02d" % d)["steps"]) / 60 for d in range(1, 29)]
print("warm-up minutes: %.1f to %.1f" % (min(days), max(days)))
assert 4.4 <= min(days) and max(days) <= 5.6, days

# ---------------------------------------------------------------------------------- resting costs nothing
R = M["rules"] if "rules" in M else importlib.import_module("app.rules")
assert R.streak_after("2026-12-10", 4, "2026-12-12") == 1 and R.streak_after("2026-12-10", 4, "2026-12-12", R.cover_day("2026-12-10")) == 5
assert R.streak_now("2026-12-10", 4, "2026-12-12", "2026-12-11") == 4 and R.streak_now("2026-12-10", 4, "2026-12-13", "2026-12-11") == 0
rest = person("rest@example.com", "Rest")
as_user(rest)
before = call("get_trip")
r = ok(call("rest_stop", 120))
after = call("get_trip")
assert r["streak"] == 1 and after["progress"] == before["progress"] == {} and after["singer"]["minutes"] == 2
as_user(None)
assert denied("rest_stop", 5)

# ---------------------------------------------------------------------------------- a name is never made from an email address
nameless = person("private.person@example.com")
as_user(nameless)
ok(call("save_singer", {"settings": {"board": True}}))
as_user(None)
assert "rivate" not in json.dumps(call("get_board")), "the leaderboard showed part of an email address"

# ---------------------------------------------------------------------------------- the teacher's page
import anvil  # noqa: E402


def wav(secs, rate=16000):
    n = int(secs * rate)
    d = b"\0\0" * n
    h = b"RIFF" + (36 + len(d)).to_bytes(4, "little") + b"WAVEfmt " + (16).to_bytes(4, "little") + (1).to_bytes(2, "little") * 2 \
        + rate.to_bytes(4, "little") + (rate * 2).to_bytes(4, "little") + (2).to_bytes(2, "little") + (16).to_bytes(2, "little") + b"data" + len(d).to_bytes(4, "little")
    return anvil.BlobMedia("text/html", h + d, name="my full name.wav")


def fresh():
    for k in [k for k in list(anvil.server.session._d) if k.startswith("rate_")]:
        del anvil.server.session[k]


tea, other = person("teacher@example.com", "Ms. Rivera"), person("other@example.com", "Mr. Else")
HW = {"title": "Week one", "kind": "five", "low": 57, "high": 69, "tries": 3, "due": "2027-01-10", "note": "Softly.", "teacher": "Ms. Rivera"}
as_user(None)
assert denied("studio_home") and denied("studio_save_homework", HW) and denied("melody_save", {})
as_user(tea)
bad(call("studio_save_homework", dict(HW, teacher="me@example.com")), "no email address as a signature")
bad(call("studio_save_homework", dict(HW, high=60)), "range too small")
bad(call("studio_save_homework", dict(HW, kind="nonsense")))
h1 = ok(call("studio_save_homework", HW))
lv = call("studio_level", "try:" + h1["id"])
assert lv["do"] == 57 and len(lv["steps"]) == 6 and lv["do"] + max(n[0] for n in lv["steps"][-1]["notes"]) == 69, "the exercise covers exactly the chosen range"
assert call("studio_level", "try:" + ok(call("studio_save_homework", dict(HW, kind="harm:twinkle")))["id"])["steps"][-1]["kind"] == "harmony"
as_user(None)
fresh()
p = ok(call("homework_peek", h1["code"].lower()))["homework"]
assert p["teacher"] == "Ms. Rivera" and "teacher@" not in json.dumps(p) and "id" not in p and "student" not in json.dumps(p)
bad(call("homework_peek", "AAAAAAAA"))
for wrong in ["", "sam@example.com", "06 12 34 56 78", "https://x.y"]:
    bad(call("homework_join", h1["code"], wrong), wrong)
sam = ok(call("homework_join", h1["code"], "Sam"))["token"]
sam2 = ok(call("homework_join", h1["code"], "sam"))["token"]
assert sam not in json.dumps([dict(r) for r in T.homework_students.search()], default=str), "only a hash of the key is stored"
ATT = {"score": .8, "seconds": 60, "notes": [{"m": 60, "n": 6, "good": 6, "kind": ""}, {"m": 67, "n": 6, "good": 1, "kind": "low"}, {"m": 999, "n": 1, "good": 1}, {"m": 64, "n": 2, "good": 1, "kind": "<b>"}]}
ok(call("homework_attempt", h1["code"], sam, ATT))
bad(call("homework_attempt", h1["code"], "x" * 32, ATT), "a made-up key")
bad(call("homework_attempt", h1["code"], None, ATT))
mine = ok(call("homework_mine", h1["code"], sam))["mine"]
assert mine["tries"] == 1 and [n["m"] for n in mine["notes"]] == [60, 64, 67] and mine["notes"][2]["kind"] == "low" and mine["notes"][1]["kind"] == ""
assert ok(call("homework_mine", h1["code"], sam2))["mine"]["name"] == "sam" and "(2)" not in json.dumps(call("homework_mine", h1["code"], sam2)), "a student learns nothing about the others"
bad(call("homework_clip", h1["code"], sam, wav(63)), "over a minute")
bad(call("homework_clip", h1["code"], sam, anvil.BlobMedia("audio/wav", b"<html>" * 50, name="x")), "not a recording")
ok(call("homework_clip", h1["code"], sam, wav(20)))
as_user(tea)
d = ok(call("studio_homework", h1["id"]))["homework"]
assert [s["name"] for s in d["students"]] == ["Sam", "sam (2)"] and d["students"][0]["clip"] and "token" not in json.dumps(d)
sid = d["students"][0]["id"]
clip = anvil.server.call("studio_clip", sid)
assert clip.content_type == "audio/wav" and clip.name == "clip.wav", "the sender's file name and type are dropped"
same = dict(mine)
same.pop("name")
assert all(d["students"][0][k] == v for k, v in same.items() if k not in ("clip", "clip_at")), "student and teacher see the same row"
# another teacher, a singer and a guest can't read or change any of it
for who in (other, None):
    as_user(who)
    if who is None:
        assert denied("studio_homework", h1["id"]) and denied("studio_clip", sid)
        continue
    bad(call("studio_homework", h1["id"]))
    bad(call("studio_delete", h1["id"]))
    bad(call("studio_close", h1["id"], True))
    bad(call("studio_remove_student", sid))
    bad(call("studio_save_homework", dict(HW, id=h1["id"])))
    assert anvil.server.call("studio_clip", sid) is None and call("studio_level", "try:" + h1["id"]) is None and not call("studio_home")["homework"]
# clips go after 60 days; leaving deletes everything
T.homework_students.get_by_id(sid)["clip_at"] = now - dt.timedelta(days=61)
as_user(tea)
call("studio_home")
assert anvil.server.call("studio_clip", sid) is None
as_user(None)
ok(call("homework_leave", h1["code"], sam))
bad(call("homework_mine", h1["code"], sam))
assert len(T.homework_attempts.search()) == 0
as_user(tea)
ok(call("studio_close", h1["id"], True))
as_user(None)
bad(call("homework_join", h1["code"], "Late"))
bad(call("homework_attempt", h1["code"], sam2, ATT))
# the teacher's own songs
as_user(tea)
SONG = {"title": "Our round", "bpm": 90, "notes": [[0, 1, "la", None], [None, 1, "", None], [4, 2, "la", None]]}
bad(call("melody_save", SONG), "the right to use it must be ticked")
m1 = ok(call("melody_save", dict(SONG, rights=True)))["id"]
for n in ([[0, 1]], [[0, 1], [40, 1]], [[0, 1], ["x", 1]], [[0, 99], [1, 1]], "abc", [[0, 1]] * 300):
    bad(call("melody_save", dict(SONG, rights=True, notes=n)), str(n)[:40])
h2 = ok(call("studio_save_homework", dict(HW, kind="mel:" + m1)))
assert call("studio_level", "mel:" + m1)["steps"][0]["notes"][2][0] == 4
as_user(other)
bad(call("melody_get", m1))
bad(call("melody_delete", m1))
bad(call("melody_save", dict(SONG, id=m1)))
bad(call("studio_save_homework", dict(HW, kind="mel:" + m1)), "another teacher's song")
assert call("studio_level", "mel:" + m1) is None and call("get_level", "mel:" + m1) is None
assert "Our round" not in anvil.server.call("get_content")["json"], "never in the public songbook"
as_user(tea)
ok(call("melody_delete", m1))
assert T.homework.get(code=h2["code"])["spec"] == {} and T.homework.get(code=h2["code"])["closed"]
ok(call("studio_homework", h2["id"]))
ok(call("studio_delete", h1["id"]))
assert not [s for s in T.homework_students.search() if s["homework"] is None]
# the free studio's limits, once payments are on (the full studio is what the unlock adds)
L = M["Lifetime"]
real = L.unlocked
L.unlocked = lambda user=None, **k: False
for h in T.homework.search(teacher=tea):
    h.delete()
hs = [ok(call("studio_save_homework", HW)) for _ in range(2)]
bad(call("studio_save_homework", HW), "two open homeworks in the free studio")
as_user(None)
fresh()
for n in "abc":
    ok(call("homework_join", hs[0]["code"], n))
bad(call("homework_join", hs[0]["code"], "d"), "three students in the free studio")
L.unlocked = real
ok(call("homework_join", hs[0]["code"], "d"))

# ---------------------------------------------------------------------------------- duets
fresh()
D = {"song": "twinkle", "part": "tune", "do": 60, "name": "Ana", "late": 120, "lead": 2.5}
as_user(None)
assert denied("duet_create", D, wav(5))
as_user(ana)
for wrong in (dict(D, song="mel:1"), dict(D, name="ana@example.com"), dict(D, name=""), dict(D, part="second", song="grace"), dict(D, do="x")):
    bad(call("duet_create", wrong, wav(5)), str(wrong))
bad(call("duet_create", D, wav(77)))
bad(call("duet_create", D, None))
key = ok(call("duet_create", D, wav(33)))["key"]
as_user(None)
v = ok(call("duet_open", key))["duet"]
assert v["name"] == "Ana" and not v["mine"] and "@" not in json.dumps(v) and v["other"] == "second"
bad(call("duet_open", key[:-1]))
assert anvil.server.call("duet_audio", key, 1).length > 1000 and anvil.server.call("duet_audio", "nope" * 6, 1) is None
bad(call("duet_answer", key, {"name": "x@y.z"}, wav(5)))
tok = ok(call("duet_answer", key, {"name": "Friend", "late": 90}, wav(5)))["token"]
bad(call("duet_answer", key, {"name": "Second"}, wav(5)), "one answer only")
bad(call("duet_take_back", key, "wrong"))
as_user(bob)
bad(call("duet_take_back", key))
bad(call("duet_delete", key))
assert call("duet_mine") == []
as_user(None)
ok(call("duet_take_back", key, tok))
assert ok(call("duet_open", key))["duet"]["answered"] is False and anvil.server.call("duet_audio", key, 2) is None
as_user(ana)
ok(call("duet_delete", key))
bad(call("duet_open", key))
for _ in range(5):
    k5 = ok(call("duet_create", D, wav(3)))["key"]
bad(call("duet_create", D, wav(3)), "five open duets")
T.duets.get(key=k5)["expires"] = now - dt.timedelta(seconds=1)
as_user(None)
bad(call("duet_open", k5))
assert anvil.server.call("duet_audio", k5, 1) is None, "an ended duet stops playing at once"
call("get_board")
assert T.duets.get(key=k5) is None, "and is deleted on the next visit"
for u in (rest, nameless, tea, other):
    for tb in (T.singers, T.homework, T.duets):
        for x in list(tb.search()):
            if (x["user"] if tb is T.singers else x["teacher"] if tb is T.homework else x["owner"]) == u:
                x.delete()

# ---------------------------------------------------------------------------------- Privacy & Terms
if "legal_server" in M:
    as_user(ana)
    st = call("legal_state")
    assert st["signedIn"] and st["accepted_version"] is None
    ok(call("legal_accept", st["version"], "signup"))
    assert ana["legal_source"] == "signup" and call("legal_state")["accepted_version"] == st["version"]

# ---------------------------------------------------------------------------------- schema check (App Board): names only, never data
r = anvil.server.ENDPOINTS["/schema-check"](tables="users, singers,no_such_table")
json.dumps(r)
assert "email" in r["tables"]["users"] and "outfit" in r["tables"]["singers"] and r["tables"]["no_such_table"] is None, r

# ---------------------------------------------------------------------------------- every callable is covered by a permission check
# A callable that changes data without require_user / a C.require_* check is a security hole. List the public ones here.
PUBLIC = {"log_client_error", "get_me", "session_ping", "submit_feedback", "get_content", "get_level", "get_board", "legal_state", "legal_accept", "lifetime_status", "lifetime_confirm", "subscription_status", "subscription_confirm", "items_status", "items_checkout", "items_confirm",
          "homework_peek", "homework_join", "homework_mine", "homework_attempt", "homework_clip", "homework_clip_delete", "homework_leave",
          "duet_open", "duet_audio", "duet_answer", "duet_take_back", "recordings_page", "recordings_all", "recording_link", "principle_for", "principles_all",}
for name, (f, need) in sorted(anvil.server.CALLABLES.items()):
    if name in PUBLIC:
        continue
    assert need, "%s is callable by anyone: add require_user=True (or list it in PUBLIC in test_server.py)" % name

# two people saving at once: the helpers must let Anvil's TransactionConflict through, or one save is lost silently
from anvil.tables import TransactionConflict  # noqa: E402
_common = importlib.import_module("app.common")


class _Busy:
    def get_by_id(self, _): raise TransactionConflict()
    def __getitem__(self, _): raise TransactionConflict()
    def __setitem__(self, _, __): raise TransactionConflict()


for _fn, _args in (("row_by_id", ("[1,2]",)),):
    try:
        getattr(_common, _fn)(_Busy(), *_args)
    except TransactionConflict:
        continue
    raise AssertionError(_fn + " swallows a TransactionConflict")

print("ALL OK (%d server functions)" % len(anvil.server.CALLABLES))
