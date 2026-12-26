"""The trip (8 cities x 5 stops), the Songbook and the daily warm-up, written in movable-do solfege.

Notation (parse): notes separated by spaces, "name:beats" (beats default 1).
    d r m f s l t = do re mi fa so la ti; chromatic di ra ri me fi se si le li te
    ' after a name = an octave up (d'), , = an octave down (s,); - = a rest; d>s:2 = a slide from do to so over 2 beats
Lyrics: one word or syllable per note ("Twin- kle"), "_" = the same syllable carries on.
Every level is sung in the singer's own key: the browser picks "do" from their range (rules.do_for).

get_content() hands everything to the browser as ONE JSON string (cached there by CONTENT_VERSION).
Song facts are checked: keep them true when adding songs (only public-domain melodies and words).
"""
import datetime as dt
import json
import random

import anvil.server

CONTENT_VERSION = "2026-12-26a"
SOLFA = {"d": 0, "di": 1, "ra": 1, "r": 2, "ri": 3, "me": 3, "m": 4, "f": 5, "fi": 6, "se": 6, "s": 7, "si": 8, "le": 8,
         "l": 9, "li": 10, "te": 10, "t": 11}


def _pitch(name):
    oct_ = 0
    while name and name[-1] in "',":
        oct_ += 12 if name[-1] == "'" else -12
        name = name[:-1]
    if name not in SOLFA:
        raise ValueError("unknown note " + name)
    return SOLFA[name] + oct_


def parse(notes, lyrics=""):
    """'d r:2 m>s:2 -' -> [[rel, beats, lyric, glide_to], ...] (rel None = a rest)."""
    words = lyrics.split() if lyrics else []
    out, wi = [], 0
    for tok in notes.split():
        name, _, beats = tok.partition(":")
        b = float(beats) if beats else 1.0
        if name == "-":
            out.append([None, b, "", None])
            continue
        a, _, g = name.partition(">")
        lyric = ""
        if words:
            lyric = words[wi] if wi < len(words) else ""
            wi += 1
            if lyric == "_":
                lyric = ""
        out.append([_pitch(a), b, lyric, _pitch(g) if g else None])
    if words and wi != len(words):
        raise ValueError("%d notes but %d lyric words in %r" % (wi, len(words), lyrics[:40]))
    return out


# ---------------------------------------------------------------------------------------------- step builders
def L(title, text, art=""):
    return {"kind": "lesson", "title": title, "text": text, "art": art}


def HOLD(notes, bpm=72, title="Hold the notes", exact=False):
    return {"kind": "hold", "title": title, "bpm": bpm, "notes": parse(notes), "exact": exact}


def SCALE(notes, bpm=80, title="Step by step"):
    return {"kind": "scale", "title": title, "bpm": bpm, "notes": parse(notes)}


def ECHO(notes, bpm=90, title="Echo the call", blind=False):
    return {"kind": "echo", "title": title, "bpm": bpm, "notes": parse(notes), "blind": blind}


def SLIDE(notes, bpm=70, title="Slide"):
    return {"kind": "slide", "title": title, "bpm": bpm, "notes": parse(notes)}


def BREATH(goal, note="d", title=None):
    return {"kind": "breath", "title": title or "Hold it for %d seconds" % goal, "goal": goal, "notes": parse(note + ":1")}


def FREE(title="Make Pip fly"):
    return {"kind": "free", "title": title, "notes": parse("d:1")}


# ---------------------------------------------------------------------------------------------- the Songbook
SONGS: dict = {
    "twinkle": dict(title="Twinkle, Twinkle, Little Star", level="Easy", bpm=96,
                    credit="Tune: French, 1761. Words: Jane Taylor, 1806.",
                    story="Mozart wrote twelve variations on this tune. Kids in America also sing the alphabet song to it.",
                    notes="d d s s l l s:2 f f m m r r d:2 s s f f m m r:2 s s f f m m r:2 d d s s l l s:2 f f m m r r d:2",
                    lyrics="Twin- kle twin- kle lit- tle star, How I won- der what you are. Up a- bove the world so high, "
                           "Like a dia- mond in the sky. Twin- kle twin- kle lit- tle star, How I won- der what you are."),
    "mary": dict(title="Mary Had a Little Lamb", level="Easy", bpm=100,
                 credit="Words: Sarah Josepha Hale, Boston, 1830.",
                 story="Thomas Edison recited these words in 1877 as the first thing ever recorded on his phonograph.",
                 notes="m r d r m m m:2 r r r:2 m s s:2 m r d r m m m m r r m r d:4",
                 lyrics="Ma- ry had a lit- tle lamb, lit- tle lamb, lit- tle lamb, Ma- ry had a lit- tle lamb, its "
                        "fleece was white as snow."),
    "row": dict(title="Row, Row, Row Your Boat", level="Easy", bpm=100,
                credit="First printed in the United States in 1852.",
                story="It is a round: when one group reaches \"gently\", the next group starts from the top.",
                notes="d:1.5 d:1.5 d r:.5 m:1.5 m r:.5 m f:.5 s:3 d':.5 d':.5 d':.5 s:.5 s:.5 s:.5 m:.5 m:.5 m:.5 "
                      "d:.5 d:.5 d:.5 s f:.5 m r:.5 d:3",
                lyrics="Row, row, row your boat gent- ly down the stream. Mer- ri- ly, mer- ri- ly, mer- ri- ly, "
                       "mer- ri- ly, life is but a dream."),
    "sleeping": dict(title="Are You Sleeping, Brother John?", level="Easy", bpm=104,
                     credit="The French round \"Frere Jacques\", 18th century.",
                     story="Brother John is a monk who slept through the morning bells he was meant to ring.",
                     notes="d r m d d r m d m f s:2 m f s:2 s:.5 l:.5 s:.5 f:.5 m d s:.5 l:.5 s:.5 f:.5 m d "
                           "d s, d:2 d s, d:2",
                     lyrics="Are you sleep- ing, are you sleep- ing, Broth- er John, Broth- er John? Morn- ing bells "
                            "are ring- ing, morn- ing bells are ring- ing, ding dang dong, ding dang dong."),
    "london": dict(title="London Bridge Is Falling Down", level="Easy", bpm=104,
                   credit="English nursery rhyme, traditional.",
                   story="In 1968 an American bought the old London Bridge and rebuilt it in Lake Havasu City, Arizona.",
                   notes="s:1.5 l:.5 s f m f s:2 r m f:2 m f s:2 s:1.5 l:.5 s f m f s:2 r:2 s:2 m d:3",
                   lyrics="Lon- don Bridge is fall- ing down, fall- ing down, fall- ing down. Lon- don Bridge is "
                          "fall- ing down, my fair la- dy."),
    "ode": dict(title="Ode to Joy", level="Easy", bpm=108,
                credit="Ludwig van Beethoven, Symphony No. 9, 1824. Sing it on \"loo\".",
                story="Beethoven was almost completely deaf when he wrote it.",
                notes="m m f s s f m r d d r m m:1.5 r:.5 r:2 m m f s s f m r d d r m r:1.5 d:.5 d:2", lyrics=""),
    "macdonald": dict(title="Old MacDonald Had a Farm", level="Medium", bpm=112,
                      credit="Traditional farmyard song.",
                      story="Every verse adds an animal. Make up your own and keep going.",
                      notes="d d d s, l, l, s,:2 m m r r d:3 s, d d d s, l, l, s,:2 m m r r d:3",
                      lyrics="Old Mac- Don- ald had a farm, E- I- E- I- O. And on his farm he had a cow, "
                             "E- I- E- I- O."),
    "clementine": dict(title="Oh My Darling, Clementine", level="Medium", bpm=108,
                       credit="American western ballad, usually credited to Percy Montrose, 1884.",
                       story="A comic ballad about a miner's daughter in the California Gold Rush.",
                       notes="d:.75 d:.25 d s, m:.75 m:.25 m d d:.75 m:.25 s s f:.5 m:.5 r:2 r:.75 m:.25 f f m:.75 r:.25 "
                             "m d d:.75 m:.25 r s, t,:.5 r:.5 d:2",
                       lyrics="Oh my dar- ling, oh my dar- ling, oh my dar- ling, Clem- en- tine, thou art lost and "
                              "gone for- ev- er, dread- ful sor- ry, Clem- en- tine."),
    "birthday": dict(title="Happy Birthday to You", level="Medium", bpm=100,
                     credit="Tune from \"Good Morning to All\" by Patty and Mildred Hill, Kentucky, 1893.",
                     story="The Hill sisters first wrote it as a morning greeting for a kindergarten class.",
                     notes="s,:.75 s,:.25 l, s, d t,:2 s,:.75 s,:.25 l, s, r d:2 s,:.75 s,:.25 s m d t, l,:2 "
                           "f:.75 f:.25 m d r d:2",
                     lyrics="Hap- py birth- day to you, hap- py birth- day to you, hap- py birth- day dear Pip- py, "
                            "hap- py birth- day to you!"),
    "yankee": dict(title="Yankee Doodle", level="Medium", bpm=120,
                   credit="Sung in the American Revolutionary War, 1770s.",
                   story="British soldiers sang it to tease the colonists, who took it over as their own. It is now "
                         "Connecticut's state song.",
                   notes="d d r m d m r s, d d r m d:2 t,:2 d d r m f m r d t, s, l, t, d:2 d:2",
                   lyrics="Yan- kee Doo- dle went to town a- rid- ing on a po- ny, stuck a fea- ther in his cap and "
                          "called it mac- a- ro- ni."),
    "jingle": dict(title="Jingle Bells", level="Medium", bpm=116,
                   credit="James Lord Pierpont, published 1857 as \"One Horse Open Sleigh\".",
                   story="In 1965 two astronauts on Gemini 6 played it in space on a harmonica and little bells.",
                   notes="m m m:2 m m m:2 m s d:1.5 r:.5 m:4 f f f:1.5 f:.5 f m m m:.5 m:.5 m r r m r:2 s:2 "
                         "m m m:2 m m m:2 m s d:1.5 r:.5 m:4 f f f:1.5 f:.5 f m m m:.5 m:.5 s s f r d:4",
                   lyrics="Jin- gle bells, jin- gle bells, jin- gle all the way. Oh what fun it is to ride in a one- "
                          "horse o- pen sleigh, hey! Jin- gle bells, jin- gle bells, jin- gle all the way. Oh what fun "
                          "it is to ride in a one- horse o- pen sleigh."),
    "grace": dict(title="Amazing Grace (first lines)", level="Hard", bpm=76,
                  credit="Words: John Newton, 1779. Tune: \"New Britain\", printed in the United States in 1829.",
                  story="It is slow, so every note is long: a real test of steady breath.",
                  notes="s, d:2 m:.5 d:.5 m:2 r d:2 l, s,:2 s, d:2 m:.5 d:.5 m:2 r s:3",
                  lyrics="A- ma- zing _ grace how sweet the sound that saved a _ wretch like me."),
    "anthem": dict(title="The Star-Spangled Banner (opening)", level="Hard", bpm=84,
                   credit="Words: Francis Scott Key, 1814. Tune: John Stafford Smith. US national anthem since 1931.",
                   story="Key wrote the words after watching a night-long battle at Fort McHenry in Baltimore.",
                   notes="s:.75 m:.25 d m s d':2 m':.75 r':.25 d' m fi s:2 s:.5 s:.5 m':1.5 r':.5 d' t:2 "
                         "l:.75 t:.25 d':2 d' s m d:2",
                   lyrics="O- oh say can you see, by the dawn's ear- ly light, what so proud- ly we hailed at the "
                          "twi- light's last gleam- ing."),
}
SONG_ORDER = ["twinkle", "mary", "row", "sleeping", "london", "ode", "macdonald", "clementine", "birthday", "yankee",
              "jingle", "grace", "anthem"]


def SONG(key, title=None):
    s = SONGS[key]
    return {"kind": "song", "title": title or s["title"], "bpm": s["bpm"], "song": key,
            "notes": parse(s["notes"], s["lyrics"])}


# ---------------------------------------------------------------------------------------------- the harmony stops
# A second voice for eight tunes, written note against note. The rules (tools/testing/test_server.py checks every note):
# it belongs to the chord under it, it is three to nine semitones from the tune, and never the same note or an octave of
# it, so hearing the tune through the speakers can never score. One chord name a sung note.
CHORDS = {"C": (0, 4, 7), "F": (5, 9, 0), "G": (7, 11, 2), "G7": (7, 11, 2, 5)}
HARMONY: dict = {
    "twinkle": dict(city="ny",
        notes="m m m m f f m:2 d d d d t, t, m:2 m m r r d d t,:2 m m r r d d t,:2 m m m m f f m:2 d d d d t, "
              "t, s,:2",
        chords="C C C C F F C F F C C G G C C C G7 G7 C C G C C G7 G7 C C G C C C C F F C F F C C G G C"),
    "mary": dict(city="na",
        notes="s, s, s, s, s, s, s,:2 t, t, t,:2 d d d:2 d s, s, s, d d d d t, t, t, t, s,:4",
        chords="C C C C C C C G G G C C C C C C C C C C C G G G G C"),
    "sleeping": dict(city="no",
        notes="s, s, s, s, s, s, s, s, d d d:2 d d m:2 m:.5 m:.5 m:.5 d:.5 d m m:.5 m:.5 m:.5 d:.5 s, m, m, r, "
              "m,:2 m, r, m,:2",
        chords="C C C C C C C C C C C C C C C C C C C C C C C C C C C G C C G C"),
    "row": dict(city="ch",
        notes="m,:1.5 m,:1.5 m, s,:.5 s,:1.5 s, s,:.5 d d:.5 m:3 m:.5 m:.5 m:.5 m:.5 m:.5 m:.5 d:.5 d:.5 d:.5 "
              "s,:.5 s,:.5 s,:.5 t, r:.5 d t,:.5 s,:3",
        chords="C C C C C C C C C C C C C C C C C C C C C C G7 G7 C G7 C"),
    "macdonald": dict(city="de",
        notes="m, m, m, m, f, f, m,:2 s, s, s, s, m,:3 m, m, m, m, m, f, f, m,:2 s, s, s, s, s,:3",
        chords="C C C C F F C C C G G C C C C C C F F C C C G G C"),
    "clementine": dict(city="gc",
        notes="m,:.75 m,:.25 m, m, s,:.75 s,:.25 s, s, s,:.75 d:.25 d d d:.5 d:.5 t,:2 t,:.75 t,:.25 r r d:.75 "
              "s,:.25 s, s, s,:.75 s,:.25 t, t, s,:.5 s,:.5 s,:2",
        chords="C C C C C C C C C C C C C C G G G G7 G7 C C C C C C G G G G C"),
    "birthday": dict(city="lv",
        notes="m,:.75 m,:.25 m, m, m, r,:2 r,:.75 r,:.25 r, r, s, m,:2 m,:.75 m,:.25 d d s, s, f,:2 l,:.75 "
              "l,:.25 s, s, s, s,:2",
        chords="C C C C C G G G G G G C C C C C C G F F F C C G C"),
    "ode": dict(city="hw",
        notes="d d d m m r d t, s, s, s, s, s,:1.5 s,:.5 t,:2 d d d m m r d t, s, s, s, s, s,:1.5 s,:.5 s,:2",
        chords="C C C C C G7 C G C C C C C C G C C C C C G7 C G C C C C G C C"),
}
HARMONY_ORDER = ["twinkle", "mary", "sleeping", "row", "macdonald", "clementine", "birthday", "ode"]


def _half(notes):
    """The first phrase: up to the long note nearest the middle (at most 14 sung notes)."""
    n = min(14, max(6, len(notes) // 2))
    best = n
    for i in range(max(4, n - 4), min(len(notes), n + 1)):
        if notes[i - 1][1] >= 1.5:
            best = i
    return notes[:best]


def harmony_steps(key):
    s, h = SONGS[key], HARMONY[key]
    part = parse(h["notes"], s["lyrics"])
    tune = [[n[0], n[1]] for n in parse(s["notes"])]
    return [
        L("The second voice", "The organ sings the tune you know. You sing the other part: the red and white pipes. The "
          "tune is the thin blue line. Put on headphones, so Pip hears you and not the organ.", "listen"),
        {"kind": "scale", "title": "Your part on its own", "bpm": s["bpm"], "notes": _half(part)},
        {"kind": "harmony", "title": s["title"], "bpm": s["bpm"], "song": key, "notes": part, "tune": tune},
    ]


def harmony_level(key):
    return {"key": "harm:" + key, "title": SONGS[key]["title"] + ", second voice", "region": HARMONY[key]["city"], "n": 0,
            "boss": False, "tip": "Sing the second voice while the organ holds the tune.", "steps": harmony_steps(key)}


# ---------------------------------------------------------------------------------------------- the trip
REGIONS: list = [
    dict(key="ny", title="Broadway Lights", skill="Your first notes", levels=[
        dict(key="ny1", title="Hello, Pip", tip="Sing anything: Pip flies on your voice.", steps=[
            L("Meet Pip", "Pip is a songbird who flies on your voice. Sing higher and Pip flies up; sing lower and Pip "
              "comes down. Sit or stand tall, let your shoulders drop, and sing on an easy \"ooh\" or \"la\".", "pip"),
            FREE("Make Pip fly"),
            HOLD("d:4", 72, "Your home note: do")]),
        dict(key="ny2", title="Match the pipe", tip="Listen first, then keep Pip inside the pipe.", steps=[
            L("Listen, then sing", "First the pipe organ plays and a ghost Pip flies the notes. Then it is your turn: "
              "keep Pip inside each pipe and it powers up gold.", "listen"),
            HOLD("d:4 -:1 m:4", 72, "Do and mi"),
            HOLD("d:4 -:1 s:4", 72, "Do and so"),
            HOLD("m:3 -:1 d:3 -:1 s:3", 72, "Mix them up")]),
        dict(key="ny3", title="First steps", tip="Neighbouring notes: do, re, mi.", steps=[
            SCALE("d:2 r:2 m:2", 76, "Step up: do re mi"),
            SCALE("m:2 r:2 d:2", 76, "Step down: mi re do"),
            SCALE("d:2 r:2 m:2 r:2 d:3", 76, "Up and back")]),
        dict(key="ny4", title="Broadway breath", tip="Breathe low and let the air out slowly.", steps=[
            L("Breathe low", "Put a hand on your belly. Breathe in through your nose so your hand moves out and your "
              "shoulders stay down. Then let the air out slowly on a steady \"ooh\".", "breath"),
            BREATH(5, "d", "Hold do for 5 seconds"),
            BREATH(7, "m", "Hold mi for 7 seconds")]),
        dict(key="ny5", title="Twinkle in Times Square", tip="Your first whole song.", boss=True, steps=[
            L("Showtime!", "Your first song. The organ plays along quietly so you never sing alone, and the words sit "
              "on top of each pipe. Headphones help Pip hear only you.", "show"),
            SONG("twinkle")]),
    ]),
    dict(key="na", title="Music Row", skill="Scales", levels=[
        dict(key="na1", title="Five-note climb", tip="Five steps up to so and back.", steps=[
            SCALE("d r m f s:2", 80, "Climb to so"),
            SCALE("s f m r d:2", 80, "Back down"),
            SCALE("d r m f s f m r d:2", 84, "There and back")]),
        dict(key="na2", title="The do-re-mi ladder", tip="All eight steps of the major scale.", steps=[
            L("The major scale", "Eight steps from do to the next do. Almost every song on this trip is built from "
              "these steps. Keep the top notes light, like they float.", "ladder"),
            SCALE("d r m f s l t d':2", 72, "All the way up"),
            SCALE("d' t l s f m r d:2", 72, "All the way down")]),
        dict(key="na3", title="Skip a step", tip="Thirds: jump over one note.", steps=[
            SCALE("d:1.5 m:1.5 r:1.5 f:1.5 m:1.5 s:1.5 f:1.5 l:1.5 s:3", 84, "Skipping up"),
            SCALE("s:1.5 m:1.5 f:1.5 r:1.5 m:1.5 d:3", 84, "Skipping down")]),
        dict(key="na4", title="Slide guitar", tip="Glide between notes without a break.", steps=[
            L("Slides", "Glide smoothly from one note to the next, like a slide guitar, without stopping the sound. A "
              "siren, \"weee-ooo\", is a slide.", "slide"),
            SLIDE("d>s:3 s:1 s>d:3 d:1", 70, "Slide up, slide down"),
            SLIDE("d>m:2 m>s:2 s>d':3 d':1", 70, "Bigger slides")]),
        dict(key="na5", title="Mary on Music Row", tip="A whole song made of steps.", boss=True, steps=[
            SONG("mary")]),
    ]),
    dict(key="no", title="Jazz Street", skill="Call and answer", levels=[
        dict(key="no1", title="Call and answer", tip="Hear a short call, sing it right back.", steps=[
            L("Call and answer", "New Orleans bands talk to each other. The horn plays a short call; you sing it right "
              "back.", "echo"),
            ECHO("d m s:2", 92, "Call one"),
            ECHO("s m d:2", 92, "Call two"),
            ECHO("d r m d:2", 92, "Call three")]),
        dict(key="no2", title="Second line", tip="Bouncy rhythms, like a street parade.", steps=[
            ECHO("d:.5 d:.5 m s:2", 100, "Bouncy rhythm"),
            ECHO("s:.5 l:.5 s:.5 m:.5 d:2", 100, "Swing it"),
            ECHO("m:.5 s:1.5 m:.5 d:1.5", 96, "Off the beat")]),
        dict(key="no3", title="Blind echo", tip="The pipes hide: sing from memory.", steps=[
            L("Sing from memory", "This time the pipes hide while you sing. They light up only when you find them.",
              "blind"),
            ECHO("d m s m d:2", 90, "Hidden call one", blind=True),
            ECHO("d r m f s:2", 90, "Hidden call two", blind=True),
            ECHO("s f m r d:2", 90, "Hidden call three", blind=True)]),
        dict(key="no4", title="Blue note", tip="Bend mi down to me for the blues.", steps=[
            L("The blue note", "Jazz and blues lower the third note a little: \"me\" instead of \"mi\". It sounds "
              "bittersweet.", "blue"),
            SCALE("d me f s:2", 80, "Do, me, fa, so"),
            ECHO("s me d:2", 84, "Blue call"),
            ECHO("d me f fi s:2", 84, "Bluesy climb")]),
        dict(key="no5", title="Brother John's parade", tip="A round from France, sung in New Orleans style.",
             boss=True, steps=[SONG("sleeping")]),
    ]),
    dict(key="ch", title="Blues Avenue", skill="Leaps", levels=[
        dict(key="ch1", title="The big jump", tip="From do straight up to so.", steps=[
            HOLD("d:2 s:2 d:2 s:2", 76, "Do up to so"),
            HOLD("s:2 d:2 s:2 d:2", 76, "So down to do")]),
        dict(key="ch2", title="Fourth floor", tip="Do to fa, and low so to do.", steps=[
            HOLD("d:2 f:2 d:2 f:2", 76, "Do to fa"),
            HOLD("s,:2 d:2 s,:2 d:2", 76, "Low so to do")]),
        dict(key="ch3", title="Octave elevator", tip="The same note, eight steps higher.", steps=[
            L("Octaves", "An octave is the same note, higher. Men and women often sing a tune an octave apart. On this "
              "stop the exact octave counts.", "octave"),
            HOLD("d:3 d':3 d:3", 66, "Ride the elevator", exact=True),
            SCALE("d m s d':2 s m d:2", 76, "Arpeggio ride")]),
        dict(key="ch4", title="Windy City chords", tip="Sing a chord one note at a time.", steps=[
            SCALE("d m s m d:2", 88, "Major chord"),
            SCALE("d me s me d:2", 88, "Minor chord"),
            SCALE("s, d m s:2 m d s,:2", 88, "Low so to high so")]),
        dict(key="ch5", title="Row on Lake Michigan", tip="A round with long notes and quick ones.", boss=True,
             steps=[SONG("row")]),
    ]),
    dict(key="de", title="Motor City Soul", skill="Steady notes and runs", levels=[
        dict(key="de1", title="Steady engine", tip="Keep one note perfectly level.", steps=[
            L("Steady as a motor", "Keep each note perfectly still. Picture the sound rolling forward on a straight, "
              "flat road.", "steady"),
            HOLD("d:6 -:1 s:6", 60, "Long and level"),
            HOLD("m:8", 60, "One long mi")]),
        dict(key="de2", title="Breath tank", tip="Longer holds: fill up, then go slow.", steps=[
            BREATH(10, "d", "Fill the tank: 10 seconds"),
            BREATH(12, "s", "So for 12 seconds")]),
        dict(key="de3", title="Run the gears", tip="Quick notes, clean and light.", steps=[
            SCALE("d:.5 r:.5 m:.5 f:.5 s:2", 100, "First gear"),
            SCALE("d:.5 r:.5 m:.5 f:.5 s:.5 f:.5 m:.5 r:.5 d:2", 110, "Up and back fast"),
            SCALE("s:.5 l:.5 s:.5 f:.5 m:.5 r:.5 d:2", 110, "Soul run")]),
        dict(key="de4", title="Soul turn", tip="Little ornaments around a note.", steps=[
            SCALE("m:.5 f:.5 m:.5 r:.5 m:2", 90, "A little turn"),
            SCALE("s:.5 l:.5 s:.5 f:.5 s:2 m:2", 90, "Ornament"),
            SLIDE("d>m:1 m:1 m>s:1 s:2", 84, "Scoop up")]),
        dict(key="de5", title="Old MacDonald's garage", tip="E-I-E-I-O with soul.", boss=True,
             steps=[SONG("macdonald")]),
    ]),
    dict(key="gc", title="Echo Canyon", skill="Memory", levels=[
        dict(key="gc1", title="Hello, canyon", tip="Longer calls bounce back.", steps=[
            ECHO("d s:2 m d:2", 88, "Call one"),
            ECHO("s l s m:2 d:2", 88, "Call two"),
            ECHO("d r m s:2 m:2", 88, "Call three")]),
        dict(key="gc2", title="Longer echoes", tip="Seven and eight notes to remember.", steps=[
            ECHO("d m s l s:2 m d:2", 92, "Long call one"),
            ECHO("s f m r d r m:2 d:2", 92, "Long call two")]),
        dict(key="gc3", title="Hidden trail", tip="Echoes with the pipes hidden.", steps=[
            ECHO("d m r f m:2", 88, "Hidden trail one", blind=True),
            ECHO("s m f r d:2", 88, "Hidden trail two", blind=True),
            ECHO("d s, d m s:2", 88, "Hidden trail three", blind=True)]),
        dict(key="gc4", title="Canyon slides", tip="Glide down into the canyon and back up.", steps=[
            SLIDE("d>s:2 s>m:2 m>d:2", 72, "Into the canyon"),
            SLIDE("s,>d:2 d>s:2 s>d':2 d':2", 72, "Up the canyon wall")]),
        dict(key="gc5", title="Clementine", tip="A gold-rush ballad.", boss=True, steps=[SONG("clementine")]),
    ]),
    dict(key="lv", title="Neon Showroom", skill="Range and power", levels=[
        dict(key="lv1", title="Siren lights", tip="Stretch from low to high, gently.", steps=[
            L("Warm up the range", "Sirens stretch your voice gently from low to high. Stay light at the top. Never "
              "push or shout.", "siren"),
            SLIDE("s,>s:3 s>s,:3", 60, "Low-high siren"),
            SLIDE("d>d':3 d'>d:3", 60, "Octave siren")]),
        dict(key="lv2", title="High rollers", tip="Up near the top of your range.", steps=[
            SCALE("s l t d':2 t l s:2", 80, "Up near the top"),
            HOLD("l:3 d':3 l:3", 72, "High and easy")]),
        dict(key="lv3", title="Low lounge", tip="Warm, low notes.", steps=[
            SCALE("d t, l, s,:2 l, t, d:2", 76, "Down in the basement"),
            HOLD("s,:3 l,:3 s,:3", 70, "Low and warm")]),
        dict(key="lv4", title="Power notes", tip="Big notes from steady breath.", steps=[
            L("Power without pushing", "Big notes come from steady breath, not a tight throat. Open your mouth, keep "
              "your jaw loose and let the sound ring.", "power"),
            HOLD("s:4 d':6", 66, "Ring out"),
            BREATH(8, "s", "Hold the power note")]),
        dict(key="lv5", title="Happy Birthday, Pip", tip="Everybody's favourite party song.", boss=True,
             steps=[SONG("birthday")]),
    ]),
    dict(key="hw", title="Walk of Fame", skill="Performing", levels=[
        dict(key="hw1", title="Screen test", tip="A quick, bright song.", steps=[SONG("yankee")]),
        dict(key="hw2", title="Holiday special", tip="Fast words, big smile.", steps=[SONG("jingle")]),
        dict(key="hw3", title="The ballad", tip="Slow and smooth.", steps=[
            L("Sing a ballad", "Slow songs show off long, smooth notes. Breathe at the end of a line, never in the "
              "middle of a word.", "ballad"),
            SONG("grace")]),
        dict(key="hw4", title="Encore", tip="Two songs back to back.", steps=[SONG("ode"), SONG("london")]),
        dict(key="hw5", title="The Big Finale", tip="The opening of the national anthem.", boss=True, steps=[
            L("The Big Finale", "The opening of the US national anthem has the biggest jump of the whole trip, from do "
              "up to high mi. Any octave counts. Breathe before \"by the dawn's\" and enjoy it.", "finale"),
            SONG("anthem")]),
    ]),
]

LEVELS: dict = {}
ORDER: list = []
for _ri, _r in enumerate(REGIONS):
    for _li, _lv in enumerate(_r["levels"]):
        _lv["region"] = _r["key"]
        _lv["n"] = _li + 1
        _lv["boss"] = bool(_lv.get("boss"))
        LEVELS[_lv["key"]] = _lv
        ORDER.append(_lv["key"])
REGION_LEVELS: dict = {r["key"]: [lv["key"] for lv in r["levels"]] for r in REGIONS}


def song_level(key):
    s = SONGS[key]
    return {"key": "song:" + key, "title": s["title"], "region": "", "n": 0, "boss": False, "tip": s["story"],
            "steps": [SONG(key)]}


def rel_range(steps):
    rels = []
    for st in steps:
        for n in st.get("notes") or []:
            if n[0] is not None:
                rels.append(n[0])
            if n[3] is not None:
                rels.append(n[3])
    return (min(rels), max(rels)) if rels else (0, 7)


# ---------------------------------------------------------------------------------------------- the daily warm-up
WARM_ECHOES = ["d m s m d:2", "s f m r d:2", "d r m s:2 m:2", "d s, d m s:2", "m s l s m:2 d:2", "s m d m s:2",
               "d:.5 r:.5 m:.5 d:.5 s:2", "l s m r d:2"]


def CALM(title, text, seconds, breath=False):
    """A timed step without the microphone."""
    return {"kind": "calm", "title": title, "text": text, "seconds": seconds, "breath": breath}


LOOSE = [("Loosen up", "Roll your shoulders back three times. Let your jaw hang and yawn once."),
         ("Shake it out", "Shake your hands and arms, then let your shoulders drop. Unclench your teeth."),
         ("Stand tall", "Feet a little apart, knees soft. Turn your head slowly left, then right.")]
WARM_SCALES = ["d r m f s f m r d:2", "s f m r d:2", "d m r f m s f r d:2", "d r m r d m s m d:2"]


def warmup(day):
    """About five minutes, a little different every day (seeded by the date): loosen, breathe, hum, lip-trill slides, one
    pattern climbing by half steps, a long note, two echoes, a sip of water. Gentle first, never high or loud."""
    rnd = random.Random(str(day))

    def moved(notes, k):
        return [[None if n[0] is None else n[0] + k, n[1], n[2], None if n[3] is None else n[3] + k] for n in parse(notes)]
    a, b = rnd.choice(LOOSE), rnd.choice(["Hum with your lips just touching. Feel it buzz in your nose.",
                                          "Hum as if something tastes good. Soft is right."])
    sc, ec = rnd.choice(WARM_SCALES), rnd.sample(WARM_ECHOES, 2)
    steps = [
        CALM(a[0], a[1], 20),
        CALM("Breathe low", "Hand on your belly. In through the nose while Pip grows, out on a soft \"sss\" while Pip shrinks.", 44, True),
        dict(HOLD("d:4 -:1 r:4 -:1 d:4", 76, "Hum three notes"), text=b),
        dict(SLIDE("d>s:3 s>d:3", 66, "Lip-trill slide"), text="Blow through loose lips, \"brrr\", and glide up and down. A soft \"ooh\" works too."),
        dict(SLIDE("s>d:2 d>s:2 s>d:2", 66, "Little siren"), text="A quiet \"wee-ooh\", like a toy fire engine far away."),
    ]
    for k in range(5):
        st = {"kind": "scale", "title": "Pattern %d of 5" % (k + 1), "bpm": 100, "notes": moved(sc, k),
              "text": "The same pattern, a half step higher each time. Light at the top."}
        if k:
            st["listen"] = False
        steps.append(st)
    steps += [
        dict(BREATH(rnd.choice([6, 8]), rnd.choice(["d", "m"]), None), text="One easy note. Let the air out slowly."),
        dict(ECHO(ec[0], 92, "Echo one"), text="Listen, then answer from memory."),
        dict(ECHO(ec[1], 92, "Echo two"), text="Listen, then answer from memory."),
        CALM("A sip of water", "That's it. Your voice is awake. Drink a little before the first song.", 12),
    ]
    return {"key": "warmup", "title": "Warm-up of the day", "region": "", "n": 0, "boss": False,
            "tip": "Five gentle minutes, new every day.", "steps": steps}


CITIES: dict = {"ny": ("New York", "NY"), "na": ("Nashville", "TN"), "no": ("New Orleans", "LA"), "ch": ("Chicago", "IL"),
          "de": ("Detroit", "MI"), "gc": ("Grand Canyon", "AZ"), "lv": ("Las Vegas", "NV"), "hw": ("Hollywood", "CA")}


def all_content():
    regions = []
    for r in REGIONS:
        regions.append({"key": r["key"], "title": r["title"], "skill": r["skill"], "levels": r["levels"],
                        "city": CITIES[r["key"]][0], "st": CITIES[r["key"]][1]})
    songs = []
    for k in SONG_ORDER:
        s = SONGS[k]
        lo, hi = rel_range([SONG(k)])
        songs.append({"key": k, "title": s["title"], "level": s["level"], "bpm": s["bpm"], "credit": s["credit"],
                      "story": s["story"], "span": hi - lo, "notes": len(parse(s["notes"])), "lo": lo, "hi": hi,
                      "harmony": k in HARMONY})
    return {"version": CONTENT_VERSION, "regions": regions, "order": ORDER, "songs": songs,
            "harmony": [{"key": k, "title": SONGS[k]["title"], "city": HARMONY[k]["city"]} for k in HARMONY_ORDER]}


_CACHE: dict = {}


@anvil.server.callable
def get_content(have_version=None):
    """Everything the browser needs to draw the trip and play any level, as one JSON string (anyone may read it).
    have_version = the copy the browser already keeps: then only {"version"} comes back."""
    if have_version == CONTENT_VERSION:
        return {"version": CONTENT_VERSION, "json": None}
    if "json" not in _CACHE:
        _CACHE["json"] = json.dumps(all_content(), separators=(",", ":"))
    return {"version": CONTENT_VERSION, "json": _CACHE["json"]}


@anvil.server.callable
def get_level(key, day=None):
    """One playable level: a trip stop, a song ("song:<key>") a second voice ("harm:<key>") or today's
    warm-up ("warmup")."""
    key = str(key or "")
    if key in LEVELS:
        lv = LEVELS[key]
    elif key.startswith("song:") and key[5:] in SONGS:
        lv = song_level(key[5:])
    elif key.startswith("harm:") and key[5:] in HARMONY:
        lv = harmony_level(key[5:])
    elif key == "warmup":
        d = str(day or dt.date.today().isoformat())[:10]
        lv = warmup(d)
    else:
        return None
    lo, hi = rel_range(lv["steps"])
    out = dict(lv)
    out["rmin"], out["rmax"] = lo, hi
    return out
