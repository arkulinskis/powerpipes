"""The bridge to PowerPipes' JavaScript engines (theme/assets/pp-*.js), so Forms never touch window.PP directly.

    pp.js(x) / pp.py(x)          Python data -> JS object, JS object -> Python data (always through JSON)
    pp.today()                   the singer's own date "YYYY-MM-DD"
    pp.jingle(kind)              win, ok, pop, nope, star
    pp.play(midi, seconds)       one note on the pipe organ
    pp.letter(midi)              "C4"
    pp.mic_supported()           the browser can use a microphone
    pp.art_pip / art_postcard / art_medal / art_range   SVG drawn by pp-art.js
"""
import json

from anvil.js import window


def js(x):
    return window.JSON.parse(json.dumps(x))


def py(x):
    if x is None:
        return None
    s = window.JSON.stringify(x)
    return None if s is None else json.loads(s)


def PP():
    return window.PP


def today():
    d = window.Date()
    return "%04d-%02d-%02d" % (d.getFullYear(), d.getMonth() + 1, d.getDate())


def jingle(kind):
    try:
        window.PP.audio.jingle(kind)
    except Exception:
        pass


def play(midi, seconds=1.2):
    window.PP.audio.ensure()
    window.PP.audio.play(midi, seconds)


def letter(midi):
    return str(window.PP.letter(midi)) if midi else ""


def mic_supported():
    return bool(window.PP.mic.supported())


def stop_mic():
    try:
        window.PP.mic.stop()
    except Exception:
        pass


def art_pip(outfit="scarf", mood=""):
    return str(window.PP.art.pip(outfit or "scarf", mood or ""))


def art_postcard(region, locked=False):
    return str(window.PP.art.postcard(region, bool(locked)))


def art_stars(n, size=22):
    return str(window.PP.art.stars(int(n or 0), size))


def art_medal(kind, on=True):
    return str(window.PP.art.medal(kind, bool(on)))


def art_range(low, high, voice=None):
    return str(window.PP.art.range(js({"low": low or 0, "high": high or 0, "voice": voice})))


def store_get(key, default=None):
    try:
        v = window.localStorage.getItem("powerpipes." + key)
    except Exception:
        return default
    if v is None:
        return default
    try:
        return json.loads(v)
    except Exception:
        return default


def store_set(key, value):
    try:
        window.localStorage.setItem("powerpipes." + key, json.dumps(value))
    except Exception:
        pass


def store_del(key):
    try:
        window.localStorage.removeItem("powerpipes." + key)
    except Exception:
        pass
