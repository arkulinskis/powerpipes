"""PowerPipes' game rules, shared by the browser (guests keep their trip in this browser) and the server (accounts).
Pure Python that runs in both places: no Anvil imports, no typing, small loops only.

    stars_for(score)                  0..3 stars from a 0..1 score (50% / 70% / 85%)
    level_open(order, prog, key)      a stop opens once the stop before it has at least one star
    region_done(levels, prog)         every stop of a city passed = its postcard
    outfits_for(stars)                Pip's outfits unlocked by the stars on the trip
    badges_for(stats)                 the badges earned
    streak_after(last_day, streak, today)  days in a row ("YYYY-MM-DD" strings)
    voice_type(low, high)             the closest voice type for a range
    do_for(rmin, rmax, low, high)     the MIDI note for "do" so a level sits inside the singer's range
"""
import datetime

STAR_MARKS = (0.5, 0.7, 0.85)
# the singer's settings: names on the pipes, how close counts (cents), any octave counts, organ volume while you sing,
# microphone delay (seconds), shown on the leaderboard, Quiet house mode, suggest breaks
SETTING_CHOICES = {"names": ("solfege", "letters", "off"), "tol": (30, 50, 70), "fold": (True, False),
                   "guide": (0, 0.25, 0.5, 0.75), "latency": (0.05, 0.12, 0.2, 0.3), "board": (True, False),
                   "quiet": (True, False), "rest": (True, False)}
DEFAULT_SETTINGS = {"names": "solfege", "tol": 70, "fold": True, "guide": 0.5, "latency": 0.12, "board": False,
                    "quiet": False, "rest": True}


def clean_settings(old, changes):
    s = dict(DEFAULT_SETTINGS)
    s.update(old or {})
    for k in changes or {}:
        v = changes[k]
        if k in SETTING_CHOICES and v in SETTING_CHOICES[k]:
            s[k] = v
    return s


def stars_for(score):
    s = float(score or 0)
    if s >= STAR_MARKS[2]:
        return 3
    if s >= STAR_MARKS[1]:
        return 2
    if s >= STAR_MARKS[0]:
        return 1
    return 0


def level_open(order, prog, key):
    """order = the trip's level keys in order; prog = {key: {"stars": n, ...}}."""
    if key not in order:
        return False
    i = order.index(key)
    if i == 0:
        return True
    before = prog.get(order[i - 1]) or {}
    return (before.get("stars") or 0) >= 1


def region_done(level_keys, prog):
    for k in level_keys:
        if ((prog.get(k) or {}).get("stars") or 0) < 1:
            return False
    return True


# (key, name, stars needed)
OUTFITS = [
    ("scarf", "Star-spangled scarf", 0),
    ("bowtie", "Red bow tie", 6),
    ("cowboy", "Nashville hat", 15),
    ("headphones", "Studio headphones", 25),
    ("beret", "Jazz beret", 36),
    ("shades", "Neon shades", 50),
    ("tophat", "Broadway top hat", 64),
    ("cape", "Showstopper cape", 80),
    ("crown", "Hollywood crown", 100),
]


def outfits_for(stars):
    out = []
    for o in OUTFITS:
        if (stars or 0) >= o[2]:
            out.append(o[0])
    return out


def next_outfit(stars):
    for o in OUTFITS:
        if (stars or 0) < o[2]:
            return {"key": o[0], "name": o[1], "need": o[2]}
    return None


# (key, title, how to earn it, medal picture)
BADGES = [
    ("first", "First note", "Finish your first stop.", "note"),
    ("perfect", "Gold pipes", "Get three stars on any stop.", "crown"),
    ("streak3", "Three in a row", "Sing three days in a row.", "fire"),
    ("streak7", "Week of song", "Sing seven days in a row.", "fire"),
    ("breath10", "Big lungs", "Hold one note for 10 seconds.", "wind"),
    ("octave", "Octave explorer", "Measure a range of at least an octave.", "range"),
    ("songbird", "Songbird", "Pass three songs in the Songbook.", "mic"),
    ("city", "Postcard home", "Finish every stop in a city.", "map"),
    ("half", "Halfway there", "Pass the last stop in Chicago, halfway across.", "map"),
    ("coast", "Coast to coast", "Finish the Big Finale in Hollywood.", "crown"),
    ("minutes30", "Thirty minutes", "Sing for 30 minutes in total.", "heart"),
]


def badges_for(st):
    """st = {passed, perfect, streak_best, breath, range, songs, cities, half, coast, minutes}"""
    got = []
    checks = {
        "first": (st.get("passed") or 0) >= 1,
        "perfect": (st.get("perfect") or 0) >= 1,
        "streak3": (st.get("streak_best") or 0) >= 3,
        "streak7": (st.get("streak_best") or 0) >= 7,
        "breath10": (st.get("breath") or 0) >= 10,
        "octave": (st.get("range") or 0) >= 12,
        "songbird": (st.get("songs") or 0) >= 3,
        "city": (st.get("cities") or 0) >= 1,
        "half": bool(st.get("half")),
        "coast": bool(st.get("coast")),
        "minutes30": (st.get("minutes") or 0) >= 30,
    }
    for b in BADGES:
        if checks.get(b[0]):
            got.append(b[0])
    return got


def _day(s):
    try:
        y, m, d = str(s)[:10].split("-")
        return datetime.date(int(y), int(m), int(d))
    except Exception:
        return None


def covered(today, cover):
    """Resting is part of practice: after a rest the next day off doesn't break the streak (cover = that day)."""
    t, c = _day(today), _day(cover)
    return t is not None and c is not None and (t - c).days <= 1


def cover_day(today):
    """The day a rest taken today protects: tomorrow."""
    t = _day(today)
    return (t + datetime.timedelta(days=1)).isoformat() if t else None


def streak_after(last_day, streak, today, cover=None):
    """The streak after singing on `today`. Same day: unchanged; the day after: +1; a gap: back to 1 (unless a rest
    covered it)."""
    t, last = _day(today), _day(last_day)
    if t is None:
        return streak or 0
    if last is None:
        return 1
    gap = (t - last).days
    if gap <= 0:
        return max(1, streak or 0)
    if gap == 1 or covered(today, cover):
        return (streak or 0) + 1
    return 1


def streak_now(last_day, streak, today, cover=None):
    """The streak to show today: it survives until the end of the day after the last song."""
    t, last = _day(today), _day(last_day)
    if t is None or last is None:
        return 0
    return (streak or 0) if (t - last).days <= 1 or covered(today, cover) else 0


# (key, name, lowest, highest) in MIDI numbers, roughly what a comfortable untrained voice covers
VOICES = [
    ("bass", "Bass", 40, 60),
    ("baritone", "Baritone", 43, 64),
    ("tenor", "Tenor", 48, 67),
    ("alto", "Alto", 53, 72),
    ("mezzo", "Mezzo-soprano", 57, 76),
    ("soprano", "Soprano", 60, 79),
]
PRESETS = {"low": (45, 64), "high": (55, 74), "kid": (60, 76)}


def voice_type(low, high):
    if not low or not high:
        return None
    mid = (low + high) / 2.0
    best, gap = VOICES[0], 999
    for v in VOICES:
        g = abs((v[2] + v[3]) / 2.0 - mid)
        if g < gap:
            best, gap = v, g
    return {"key": best[0], "name": best[1], "low": best[2], "high": best[3]}


def do_for(rmin, rmax, low, high):
    """'do' as a MIDI note so the notes rmin..rmax (semitones from do) sit in low..high, centred when they fit."""
    low = int(low or 55)
    high = int(high or 74)
    if high - low < 5:
        high = low + 12
    centre = (low + high) / 2.0
    d = int(round(centre - (rmin + rmax) / 2.0))
    if rmax - rmin <= high - low - 2:
        if d + rmin < low + 1:
            d = low + 1 - rmin
        if d + rmax > high - 1:
            d = high - 1 - rmax
    return d


SKILLS = [("pitch", "Pitch", ("hold", "scale", "slide")), ("memory", "Memory", ("echo",)),
          ("songs", "Songs", ("song", "harmony")), ("breath", "Breath", ("breath",))]


def summary(prog, singer, sessions, order, region_levels):
    """Everything the Voice page shows, from the same data for guests (this browser) and accounts (the server).
    prog = {level: {stars, best, plays}}; singer = {low, high, streak, best_streak, last_day, breath, minutes};
    sessions = newest first [{kind, steps: [{kind, score}], day, seconds}]; region_levels = [[region, [keys]], ...]."""
    stars = 0
    passed = 0
    perfect = 0
    for k in order:
        s = (prog.get(k) or {}).get("stars") or 0
        stars += s
        if s >= 1:
            passed += 1
        if s >= 3:
            perfect += 1
    songs = 0
    for k in prog:
        if str(k).startswith("song:") and ((prog.get(k) or {}).get("stars") or 0) >= 1:
            songs += 1
    cities = []
    for pair in region_levels:
        if region_done(pair[1], prog):
            cities.append(pair[0])
    low = singer.get("low") or 0
    high = singer.get("high") or 0
    st = {"passed": passed, "perfect": perfect, "streak_best": singer.get("best_streak") or 0,
          "breath": singer.get("breath") or 0, "range": (high - low) if (low and high) else 0, "songs": songs,
          "cities": len(cities), "half": ((prog.get("ch5") or {}).get("stars") or 0) >= 1,
          "coast": ((prog.get("hw5") or {}).get("stars") or 0) >= 1, "minutes": singer.get("minutes") or 0}
    totals = {}
    counts = {}
    for sess in sessions[:60]:
        for step in sess.get("steps") or []:
            kind = step.get("kind")
            for sk in SKILLS:
                if kind in sk[2]:
                    totals[sk[0]] = totals.get(sk[0], 0) + float(step.get("score") or 0)
                    counts[sk[0]] = counts.get(sk[0], 0) + 1
    skills = []
    for sk in SKILLS:
        n = counts.get(sk[0], 0)
        skills.append({"key": sk[0], "name": sk[1], "value": int(round(100 * totals[sk[0]] / n)) if n else None,
                       "count": n})
    return {"stars": stars, "max_stars": 3 * len(order), "passed": passed, "perfect": perfect, "songs": songs,
            "cities": cities, "badges": badges_for(st), "outfits": outfits_for(stars), "next_outfit": next_outfit(stars),
            "skills": skills, "voice": voice_type(low, high), "stats": st}
