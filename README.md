# PowerPipes

PowerPipes teaches you to sing in tune through a road trip across America. You sing into your microphone, Pip the
songbird flies on your voice, and every stop on the map is a short lesson you pass by singing: hit enough notes and you
earn stars, open the next stop, unlock outfits for Pip and collect postcards from eight cities, from Broadway to
Hollywood. For beginners of any age (children play as guests). Built on [Anvil](https://anvil.works) as native Anvil
Forms (Python + HTML templates, a layout, custom components, RepeatingPanels); the singing stage, pitch detection, the
pipe-organ sound and all drawings are JavaScript engines in `theme/assets/pp-*.js`.

- **App repo:** github.com/arkulinskis/powerpipes (branch `master`). Anvil pulls `master`.
- **Live:** not published yet (expected https://powerpipes.anvil.app).
- **Feedback:** Prepsto link `86uwmff` ("Submit feedback" in the footer and the account menu).

## What it does

**The trip (#tour).** A hand-drawn road map: 8 cities x 5 stops = 40 levels (New York: first notes, Nashville: scales,
New Orleans: call and answer, Chicago: leaps, Detroit: steady notes and runs, Grand Canyon: memory, Las Vegas: range
and power, Hollywood: performing). The 5th stop of each city is a finale (a whole song). A stop opens once the stop
before it has a star. Side panel: the next stop, stars (of 120), streak, how many stars to the next outfit, the daily
warm-up, a guest note and the leaderboard (opt-in, first name + initial).

**The stage (#play/<key>).** Each level is a few steps: lessons (a card with Pip), hold a note, scales, echo (sing it
back from memory, no guide), slides, songs with lyrics, breath (hold one note), free singing. Every step listens first
(the pipe organ plays while a ghost Pip flies the notes), then you sing: each note is a glowing pipe and Pip fills it
gold when you are within the tolerance. Score = share of note time you hit; stars at 50 / 70 / 85 %. Results dialog:
stars, score, best, streak, unlocks (outfits, postcards, badges) and Next stop / Sing again / Map. Pause, retry, a
microphone problem panel. Tunes are moved into the singer's range (rules.do_for); any octave counts by default.

**The Songbook (#songs).** 13 traditional / public-domain songs (Twinkle, Mary, Row Row, Frere Jacques, London Bridge,
Ode to Joy, Old MacDonald, Clementine, Happy Birthday, Yankee Doodle, Jingle Bells, Amazing Grace, the Star-Spangled
Banner), filtered Easy / Medium / Hard, with your best stars.

**Practice room (#practice/tuner|range|breath).** Pitch mirror with a target note (Lower / Hear it / Higher), range
finder (lowest + highest steady note, voice type, Save my range) and breath meter (longest steady note).

**Your voice (#voice).** Voice type and range on a keyboard, stats, minutes per day for 14 days, skill meters (pitch,
memory, songs, breath), Pip's wardrobe (9 outfits unlocked by stars), 8 postcards, 11 badges, settings (note names
do-re-mi / letters / off, how close counts, organ volume while singing, microphone delay, any octave counts,
leaderboard).

**Daily warm-up (#play/warmup).** Humming, sirens, lip trills and echoes, seeded by the date (same all day).

**Guests and accounts.** Everything works without an account; a guest's trip lives in localStorage
(`powerpipes.guest`) and moves into the account on sign-up (game.bring_guest_over -> import_guest). The same
`client_code/rules.py` decides stars, unlocks, badges and streaks in the browser and on the server.

**Landing (#landing).** Hero = the real stage in a theatre marquee, Pip singing Yankee Doodle with a pretend singer;
"Sing to Pip yourself" turns on the microphone. How a stop works, the 8 cities, features, FAQ (microphone privacy,
headphones, children).

**Admin.** Overview (people, admins, feedback, singers, levels sung), Levels tab (plays, singers, pass rate, average
stars per stop and song: find the stops that are too hard), Feedback, Users, Demo data (6 fictional singers on the
leaderboard), Lifetime / Item / Plan sales (Stripe gates, off until keys are set).

**Privacy.** The microphone sound is turned into a pitch number in the browser and discarded; no audio is recorded or
sent. Only scores, settings and range are stored.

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
                Layouts/Shell; Pages/Landing, Tour, Play, Songs, Practice, Voice, Profile, Admin, Auth
                Components/Stage, TourMap, Mirror, HeroDemo, Art; Items/SongRow, LeaderRow, OutfitTile, PostcardTile,
                BadgeTile, DayBar, SkillRow, LevelStat; Dialogs/LevelCard, Results, VoicePick
server_code/    Content.py (cities, levels, songs, warm-ups), Game.py (progress, singer, leaderboard), Admin.py,
                DemoData.py, common.py, Accounts.py, Feedback.py, SchemaCheck.py, legal_server.py, payment kits
theme/assets/   pp-audio.js (pitch detection + organ), pp-art.js (Pip, map, postcards, medals, keyboard),
                pp-stage.js (the stage + practice mirror), app.css, theme.css (spinner), icon.svg + PNG icons
tools/          check.py, assets.py, make_icons.py, ui_test.py + ui/, live/drive.mjs, testing/
```
