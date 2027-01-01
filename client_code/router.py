"""Page addresses: #name/arg1/arg2 -> a page Form (open_form), with sign-in rules.

Links in templates are plain <a href="#tour">; code calls router.go("item", id).

    PAGES[name] = (who may open it, browser-tab title)   who: None = anyone, "guest" = signed out only, "user", "admin"
    NAV = the main menu (header + phone tab bar, signed-in people): (page, label, icon). At most 4.
New page: add it to PAGES, to _form() and (if it belongs in the menu) to NAV.
"""
import anvil
import anvil.js
from anvil.js import window

from . import state

PAGES = {
    "landing": (None, "Learn to sing on a road trip"),
    "auth": ("guest", "Sign in"),
    "tour": (None, "The trip"),
    "play": (None, "Sing"),
    "songs": (None, "Songbook"),
    "practice": (None, "Practice room"),
    "voice": (None, "Your voice"),
    "then": (None, "Then and now"),
    "duet": (None, "Duet by link"),
    "homework": (None, "Singing homework"),
    "teach": ("user", "Teacher studio"),
    "melody": ("user", "Your own song"),
    "principles": (None, "First principles"),
    "audio": (None, "Listen to the course"),
    "profile": ("user", "Your account"),
    "admin": ("admin", "Admin"),
}
# guests play too (their trip stays in this browser), so the menu is for everyone
NAV = [("tour", "Trip", "route"), ("songs", "Songs", "music"), ("practice", "Practice", "mic"), ("voice", "Voice", "star")]
APP_NAME = "PowerPipes"
_r: dict = {"after": "", "listening": False, "page": None}


def _form(name, args=()):
    """The page's Form class (imported when first needed, so start-up stays quick)."""
    if name == "landing":
        from .Pages.Landing import Landing
        return Landing
    if name == "auth":
        from .Pages.Auth import Auth
        return Auth
    if name == "tour":
        from .Pages.Tour import Tour
        return Tour
    if name == "play":
        from .Pages.Play import Play
        return Play
    if name == "songs":
        from .Pages.Songs import Songs
        return Songs
    if name == "practice":
        from .Pages.Practice import Practice
        return Practice
    if name == "voice":
        from .Pages.Voice import Voice
        return Voice
    if name == "then":
        from .Pages.Then import Then
        return Then
    if name == "duet":
        from .Pages.Duet import Duet
        return Duet
    if name == "homework":
        from .Pages.Homework import Homework
        return Homework
    if name == "teach" and args:
        from .Pages.TeachOne import TeachOne
        return TeachOne
    if name == "teach":
        from .Pages.Teach import Teach
        return Teach
    if name == "melody":
        from .Pages.Melody import Melody
        return Melody
    if name == "principles":
        from .Pages.Principles import Principles
        return Principles
    if name == "audio":
        from .Pages.Audio import Audio
        return Audio
    if name == "profile":
        from .Pages.Profile import Profile
        return Profile
    from .Pages.Admin import Admin
    return Admin


def parse(hash_text):
    h = (hash_text or "").lstrip("#").lstrip("!").lstrip("/").split("?")[0]
    parts = [window.decodeURIComponent(p) for p in h.split("/") if p]
    return (parts[0] if parts else ""), parts[1:]


def href(name, *args):
    """'#name/arg1/arg2' with every part URL-encoded (row ids contain brackets and commas)."""
    return "#" + "/".join([name] + [window.encodeURIComponent(str(a)) for a in args if a not in (None, "")])


def home_page():
    from . import game
    return "tour" if (state.me() or game.has_guest_trip()) else "landing"


def show():
    """Open the page for the current address."""
    name, args = parse(window.location.hash)
    if name not in PAGES:
        name, args = home_page(), []
    who = PAGES[name][0]
    if who == "guest" and state.me():
        name, args = "tour", []
    elif who in ("user", "admin") and not state.me():
        _r["after"] = window.location.hash
        name, args = "auth", []
    elif who == "admin" and not state.is_admin():
        state.toast("That page is for admins only.", "error")
        name, args = "tour", []
    window.document.title = PAGES[name][1] + " · " + APP_NAME
    window.UI_READY = False
    old = _r.get("page")
    if old is not None and hasattr(old, "leave"):
        old.leave()
    page = _form(name, args)(args=args)
    _r["page"] = page
    anvil.open_form(page)
    shell = getattr(page, "layout", None)
    if shell is not None and hasattr(shell, "refresh"):
        shell.refresh(name)  # Anvil reuses the layout between pages: tell it who is signed in and which page is open
    window.scrollTo(0, 0)
    window.UI_READY = True  # tests and screenshots wait for this


def go(name, *args):
    """Go to a page. Same address again = reload the page."""
    target = href(name, *args)
    if window.location.hash == target:
        show()
    else:
        window.location.hash = target


def full(name, *args):
    """The whole address of a page, for a link somebody sends."""
    return window.location.href.split("#")[0].split("?")[0] + href(name, *args)


def replace(name, *args):
    """Change the address without opening anything (a page that switches its own view)."""
    window.history.replaceState(None, "", href(name, *args))


def after_sign_in():
    """Where to go once someone signs in: the page they were heading for, or the trip."""
    target = _r["after"]
    _r["after"] = ""
    if target and target != window.location.hash:
        window.location.hash = target
    else:
        go("tour")


def remember_after(target):
    _r["after"] = target


def _on_hash(event):
    show()


def start():
    if not _r["listening"]:
        window.addEventListener("hashchange", anvil.js.report_exceptions(_on_hash))
        _r["listening"] = True
    show()
