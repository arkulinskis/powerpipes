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
    "The songs"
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
    ("region-hw", "region-hw-f17530fc", 7, "Walk of Fame: Performing", "en", 52, 0, "practice"),
    ("songs", "songs-df622481", 8, "The stories behind the songs", "en", 123, 0, "songs"),
]
