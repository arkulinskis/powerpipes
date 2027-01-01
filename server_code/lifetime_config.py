"""What lifetime access means in THIS app (Lifetime.py is the same in every app; this file is the app's own).

    APP_NAME   shown on the offer and on the Stripe receipt
    FREE       what everyone gets (shown on the offer, so people see what they keep)
    PAID       what $34 unlocks (shown on the offer); keep each line short
    CAPS       fair-use limits for lifetime buyers per month, e.g. {"scans": 20} (check with Lifetime.within_cap)
    FREE_CAPS  the same limits for free users, e.g. {"scans": 3}
Written by tools/lifetime_rollout.py from APP_MAKER/money/lifetime/plan.json; edit freely afterwards.
"""
APP_NAME = "PowerPipes"
PRICE = 39
FREE = ["The whole trip: 40 stops, 13 songs, 8 harmony stops, warm-ups, duets and recordings",
        "Homework for up to 3 students, 2 open at a time",
        "One song of your own"]
PAID = ["19 recordings: the course read aloud, 22 minutes",
        "Teacher studio: up to 40 students in every homework",
        "60 open homeworks at a time",
        "60 songs of your own, from MIDI, MusicXML or the note editor",
        "Your students never pay"]
CAPS = {}
FREE_CAPS = {}
