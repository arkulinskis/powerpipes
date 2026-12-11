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
assert len(lv["rows"]) == 40 + 13 + 1 and [r for r in lv["rows"] if r["key"] == "ny1"][0]["plays"] == 2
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
PUBLIC = {"log_client_error", "get_me", "session_ping", "submit_feedback", "get_content", "get_level", "get_board", "legal_state", "legal_accept", "lifetime_status", "lifetime_confirm", "subscription_status", "subscription_confirm", "items_status", "items_checkout", "items_confirm"}
for name, (f, need) in sorted(anvil.server.CALLABLES.items()):
    if name in PUBLIC:
        continue
    assert need, "%s is callable by anyone: add require_user=True (or list it in PUBLIC in test_server.py)" % name

print("ALL OK (%d server functions)" % len(anvil.server.CALLABLES))
