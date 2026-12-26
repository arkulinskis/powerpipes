# PowerPipes

PowerPipes teaches you to sing in tune through a road trip across America. You sing into your microphone, Pip the
songbird flies on your voice, and every stop on the map is a short lesson you pass by singing: hit enough notes and you
earn stars, open the next stop, unlock outfits for Pip and collect postcards from eight cities, from Broadway to
Hollywood. For beginners of any age (children play as guests). Built on [Anvil](https://anvil.works) as native Anvil
Forms (Python + HTML templates, a layout, custom components, RepeatingPanels); the singing stage, pitch detection, the
pipe-organ sound and all drawings are JavaScript engines in `theme/assets/pp-*.js`.

- **App repo:** github.com/arkulinskis/powerpipes (branch `master`). Anvil pulls `master`.
- **Live:** https://powerpipes.yourupskill.com.
- **Feedback:** Prepsto link `86uwmff` ("Submit feedback" in the footer and the account menu).

## What it does

**The trip (#tour).** A 3D road (Components/Drive, `PPN.drive`) with the eight cities and a van standing where you are; the
buttons under it choose a city, and its five stops show on the hand-drawn map (or press "Show all 40 stops"). 8 cities x 5
stops = 40 levels (New York: first notes, Nashville: scales, New Orleans: call and answer, Chicago: leaps, Detroit: steady
notes and runs, Grand Canyon: memory, Las Vegas: range and power, Hollywood: performing). The 5th stop of each city is a
finale (a whole song), and each city has an optional harmony stop. A stop opens once the stop before it has a star. Beside it:
the next stop, warm-up, stars (of 120), streak, homework code, leaderboard (opt-in, first name + initial, never from an email).

**The stage (#play/<key>).** Each level is a few steps: lessons (a card with Pip), hold a note, scales, echo (sing it
back from memory, no guide), slides, songs with lyrics, breath (hold one note), free singing. Every step listens first
(the pipe organ plays while a ghost Pip flies the notes), then you sing: each note is a glowing pipe and Pip fills it
gold when you are within the tolerance. Score = share of note time you hit; stars at 50 / 70 / 85 %. Results dialog:
stars, score, best, streak, unlocks (outfits, postcards, badges) and Next stop / Sing again / Map. Pause, retry, a
microphone problem panel. Tunes are moved into the singer's range (rules.do_for); any octave counts by default.

**The Songbook (#songs).** 13 traditional / public-domain songs (Twinkle, Mary, Row Row, Frere Jacques, London Bridge,
Ode to Joy, Old MacDonald, Clementine, Happy Birthday, Yankee Doodle, Jingle Bells, Amazing Grace, the Star-Spangled
Banner), filtered Easy / Medium / Hard, with your best stars.

**See the slide.** Every sung note is drawn against its target (pp-line.js `PP.SlideView`): gold on the note, blue while
sliding in, pink beside it, with a reason per note. In the results, in Practice (#practice/slides) and in homework.

**Harmony stops (#play/harm:<song>).** The organ holds the tune, you sing the second voice (8 songs, Content.py HARMONY; every
note is checked against the chord and the singer's range in tools/testing/test_server.py).

**Practice room (#practice/tuner|range|slides|breath).** Pitch mirror, a guided two-minute range check (pp-range.js), the same
jump sung clean and as a glide, breath meter.

**Teacher studio (#teach, #teach/<id>, #melody; server_code/Studio.py).** Homework = exercise or song, range, tempo, tries,
date, note; students join with a code and a nickname (#homework/<code>, no account), see exactly what the teacher sees, and can
leave (everything they sent is deleted). The teacher gets scores and note counts, and sound only if the student records a try
and presses "Send this clip" (deleted after 60 days). Own songs come from MIDI, MusicXML or the note editor (pp-import.js, read
in the browser) and are private to the teacher and their students.

**Duet by link (#duet, #duet/<key>; server_code/Duets.py).** Record a part, nudge it, make a link; a friend without an account
sings the other part. Only with the link, 14 days, deletable by the maker (and the second part by its singer).

**Then and now (#then).** Recordings the singer asked for, in this browser only (IndexedDB, pp-takes.js).

**Rest.** After eight minutes of singing, or when high notes keep missing or the pitch keeps jumping, Pip suggests a break.
Stopping there covers tomorrow's streak. **Quiet house mode** (Your voice, settings) measures the room first and listens closely.

**Your voice (#voice).** Voice type and range on a keyboard, stats, minutes per day for 14 days, skill meters (pitch,
memory, songs, breath), Pip's wardrobe (9 outfits unlocked by stars), 8 postcards, 11 badges, settings (note names
do-re-mi / letters / off, how close counts, organ volume while singing, microphone delay, quiet house mode, breaks, any octave counts,
leaderboard).

**Warm-up of the day (#play/warmup).** About five minutes: loosening, breathing, humming, lip trills, glides and echoes, seeded by the date (same all day). Steps can be skipped.

**Guests and accounts.** Everything works without an account; a guest's trip lives in localStorage
(`powerpipes.guest`) and moves into the account on sign-up (game.bring_guest_over -> import_guest). The same
`client_code/rules.py` decides stars, unlocks, badges and streaks in the browser and on the server.

**Landing (#landing).** A 3D road with eight organ pipes (Components/HeroRoad, pp-nd.js `PPN.hero`): click, drag, arrow keys or
your own voice fly Pip. Then the live stage with a pretend singer, "See the slide" with an example line, the teacher studio, the
eight cities, questions, videos. 3D runs only on the landing page and the trip, never while you sing a stop.

**Price.** One offer: the full teacher studio, $39 once (server_code/lifetime_config.py). Free: everything for singers, and
homework for 3 students, 2 open, 1 own song. Off (all open) until the Stripe key is set.

**Admin.** Overview (people, admins, feedback, singers, levels sung), Levels tab (plays, singers, pass rate, average
stars per stop and song: find the stops that are too hard), Feedback, Users, Demo data (6 fictional singers on the
leaderboard), Lifetime / Item / Plan sales (Stripe gates, off until keys are set).

**Privacy.** The microphone sound is turned into a pitch number in the browser and discarded. Two opt-in exceptions leave the
device, each after a click: a duet part (14 days) and a homework clip (60 days). "Then and now" stays in the browser.

## Setting it up in Anvil (once)

1. Anvil editor: **Create app → Clone from GitHub**, paste `https://github.com/arkulinskis/powerpipes`.
2. Check the **Users** service (email + password, Continue with Google, sign-up on).
3. Accept the **Schema Mismatch** alert with **"The schema of the source code is correct"**.
4. **App Secrets**: create `admin_emails` = your email (never written in the code). Run it, sign in with **Continue with
   Google** using that email (it becomes the admin), then **Publish**.
5. Admin status report (users, rows, errors): `/_/api/admin/status` while signed in as an admin.
6. Lifetime access ($34, optional): everything stays free until you add the App Secret `stripe_secret_key`.
   Gate a paid feature with `lifetime.gate("Name")` (client) and `Lifetime.unlocked(user)` (server); review buyers
   in Admin → Lifetime sales. Steps: `APP_MAKER/money/lifetime/STRIPE_SETUP.md`.

<!-- libraries:start -->
## Libraries and outside services

What this project uses besides its own code. Generated by `APP_MAKER/tools/libraries.py`; to change it, edit `APP_MAKER/libraries/catalog.py` and re-run the script.

| Name | How it gets in | Used here for |
|---|---|---|
| [Stripe Payment Links](https://stripe.com/payments/payment-links) | Outside web service | A ready-made Stripe checkout page for one product or price, shared as a link. |
| [Google Fonts](https://fonts.google.com) | Loaded from a CDN | Lilita One, Nunito |

**Built into the browser:** Canvas 2D, Web Audio API, Camera, microphone and screen, localStorage.

**Anvil platform:** Anvil, Anvil Data Tables, Anvil JS bridge (anvil.js), Anvil Secrets, Anvil Users, Anvil Email, Anvil Google service, Anvil HTTP, Anvil timezones (anvil.tz).

**Build and test tools (not shipped):** axe-core, Node.js, Headless Chrome (DevTools Protocol), PyYAML.

<!-- libraries:end -->

## Working on it

See `.claude/skills/powerpipes/SKILL.md`. In short:

```
python tools/check.py                    # Anvil's validator, JS syntax, asset hashes, server tests -> ALL CHECKS PASSED
python -I tools/ui_test.py               # the real app in the Anvil App Server (Docker) driven by headless Chrome
python -I tools/ui_test.py --shots DIR   # + screenshots of every page (desktop/phone, light/dark, guest/member)
git push origin master                   # deploy
```

## Project layout

```
client_code/    startup.py, router.py, state.py, auth.py, legal.py
                pp.py (bridge to the JS engines), game.py (the trip for guests + accounts), rules.py (shared with the server)
                Layouts/Shell; homework.py; Pages/Landing, Tour, Play, Songs, Practice, Voice, Profile, Admin, Auth, Homework, Teach, TeachOne, Melody, Duet, Then
                Components/Stage, TourMap, Mirror, HeroDemo, HeroRoad, Drive, SlideView, NoteEditor, RangeCheck, Attempts, Art; Items/SongRow, LeaderRow, OutfitTile, PostcardTile,
                BadgeTile, DayBar, SkillRow, LevelStat; Dialogs/LevelCard, Results, VoicePick
server_code/    Content.py (cities, levels, songs, warm-ups), Game.py (progress, singer, leaderboard), Studio.py (homework, own songs),
                Duets.py, Admin.py, DemoData.py, common.py, Accounts.py, Feedback.py, SchemaCheck.py, legal_server.py, payment kits
theme/assets/   pp-audio.js (pitch detection + organ), pp-art.js (Pip, map, postcards, medals, keyboard),
                pp-stage.js (the stage + practice mirror), pp-line.js (see the slide, rest), pp-range.js, pp-takes.js (recordings),
                pp-import.js (MIDI, MusicXML, note editor), pp-nd.js + nd.js (3D), app.css, theme.css (spinner), icon.svg + PNG icons
tools/          check.py, assets.py, make_icons.py, ui_test.py + ui/, live/drive.mjs, testing/
```
