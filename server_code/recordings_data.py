"""The recordings of this course. Written by APP_MAKER/new-dawn/voice_rollout.py: don't edit, run it again.

TRACKS = (id, file on Cloudflare, number of its group, title, language, seconds, 1 = free sample, page of the app it stands on)."""
COURSE = "powerpipes"
GROUPS = [
    "Broadway Lights",
    "Music Row",
    "Jazz Street",
    "Blues Avenue",
    "Motor City Soul",
    "Echo Canyon",
    "Neon Showroom",
    "Walk of Fame",
    "The songs",
    "First principles",
    "The principle behind each lesson"
]


def also(user):
    """Who may listen besides buyers and admins: nobody else in this app."""
    return False


TRACKS = [
    ("region-ny", "region-ny-61387453", 0, "Broadway Lights: Your first notes", "en", 84, 1, "practice"),
    ("region-na", "region-na-1d9e4d75", 1, "Music Row: Scales", "en", 53, 0, "practice"),
    ("region-no", "region-no-dbf9c315", 2, "Jazz Street: Call and answer", "en", 58, 0, "practice"),
    ("region-ch", "region-ch-14d8b65e", 3, "Blues Avenue: Leaps", "en", 42, 0, "practice"),
    ("region-de", "region-de-a23884bc", 4, "Motor City Soul: Steady notes and runs", "en", 40, 0, "practice"),
    ("region-gc", "region-gc-ec118863", 5, "Echo Canyon: Memory", "en", 30, 0, "practice"),
    ("region-lv", "region-lv-164bb6dd", 6, "Neon Showroom: Range and power", "en", 50, 0, "practice"),
    ("region-hw", "region-hw-ac490758", 7, "Walk of Fame: Performing", "en", 52, 0, "practice"),
    ("songs", "songs-df622481", 8, "The stories behind the songs", "en", 123, 0, "songs"),
    ("pr-en-00", "pr-en-00-14d6a11c", 9, "The first principles of learning to sing", "en", 123, 0, "principles"),
    ("pr-en-01-hear-it-first", "pr-en-01-hear-it-first-b9c8b668", 9, "Hear it first", "en", 68, 0, "principles"),
    ("pr-en-02-let-the-air-carry-it", "pr-en-02-let-the-air-carry-it-bed0033d", 9, "Let the air carry it", "en", 69, 0, "principles"),
    ("pr-en-03-stop-before-it-hurts", "pr-en-03-stop-before-it-hurts-b89b285b", 9, "Stop before it hurts", "en", 71, 0, "principles"),
    ("pr-en-04-keep-the-distances", "pr-en-04-keep-the-distances-b972ffb3", 9, "Keep the distances", "en", 72, 0, "principles"),
    ("pr-en-05-mend-the-weak-spot", "pr-en-05-mend-the-weak-spot-8578e0d4", 9, "Mend the weak spot", "en", 72, 0, "principles"),
    ("pr-en-06-sing-the-sentence", "pr-en-06-sing-the-sentence-9b06a718", 9, "Sing the sentence", "en", 69, 0, "principles"),
    ("pr-en-99-sort", "pr-en-99-sort-ca01d4da", 9, "Principle, rule or value?", "en", 178, 0, "principles"),
    ("prh-practice", "prh-practice-3a000727", 10, "Broadway Lights: Your first notes", "en", 26, 0, "pr:practice"),
    ("prh-songs", "prh-songs-e98c21d8", 10, "The stories behind the songs", "en", 25, 0, "pr:songs"),
]
