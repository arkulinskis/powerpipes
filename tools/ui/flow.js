/* The main user journey, run inside the real app (Anvil App Server) by tools/ui_test.py through tools/live/drive.mjs.
   Resolves to {ok, log}. Keep log lines ASCII (the Windows console). ADD THE APP'S OWN JOURNEYS HERE as you build
   features: every page reached, every main button pressed, the result checked on screen. */
(async function () {
  const log = [], t0 = Date.now();
  const say = (m) => log.push(((Date.now() - t0) / 1000).toFixed(1) + 's ' + m);
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  async function until(fn, what, ms) {
    const end = Date.now() + (ms || 20000);
    while (Date.now() < end) { try { const v = fn(); if (v) return v; } catch (e) {} await sleep(150); }
    throw new Error('timed out waiting for: ' + what);
  }
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => Array.from(document.querySelectorAll(s));
  const byText = (sel, text) => $$(sel).find((e) => e.textContent.trim().replace(/\s+/g, ' ') === text);
  async function click(sel, text) {
    const el = await until(() => (text ? byText(sel, text) : $(sel)), sel + (text ? ' "' + text + '"' : ''));
    el.scrollIntoView({ block: 'center' });
    el.click();
    return el;
  }
  function type(input, value) {
    input.focus();
    input.value = value;
    input.dispatchEvent(new Event('input', { bubbles: true }));
    input.dispatchEvent(new Event('change', { bubbles: true }));
  }
  async function page(hash, ready, what) {
    if (location.hash !== hash) window.UI_READY = false;  // the old page stays until the router runs
    location.hash = hash;
    await until(() => window.UI_READY && location.hash === hash && ready(), what || hash, 30000);
    await sleep(300);
  }
  const ok = (cond, msg) => { if (!cond) throw new Error('FAILED: ' + msg); say('ok   ' + msg); };

  try {
    // ---- landing (visitors): the hero stage is live
    await page('#landing', () => $('.ppn-hero'), 'landing');
    ok($('.ppn-hero a[href="#tour"]'), 'landing: hero with a start link');
    $$('.ppn-notes button')[4].click();
    await until(() => $$('.ppn-notes button')[4].classList.contains('on') && /So, /.test($('.ppn-say').textContent), 'the note so');
    $('.ppn-notes').dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight', bubbles: true }));
    await until(() => $$('.ppn-notes button')[5].classList.contains('on'), 'arrow key');
    ok(true, 'landing: the pipes play by click and by arrow key');
    await until(() => $('.ppn-demo canvas') && $('.pp-sv-svg'), 'demo stage and example line');
    ok(true, 'landing: the pretend singer and the example line');

    // ---- a guest starts the trip: the map, a locked stop, the first stop's card
    window.PP.test.mute = true;
    await click('.ppn-hero a.ui-btn.primary');
    await until(() => location.hash === '#tour' && window.UI_READY && $$('.pp-node').length === 5 && $$('.ppn-citybtn button').length === 8, 'the first city', 30000);
    ok($('.pp-node.current'), 'tour: eight cities, five stops, the first one is current');
    await click('button', 'Show all 40 stops');
    await until(() => $$('.pp-node').length === 40, 'all 40 stops');
    ok(true, 'tour: the long map shows all 40 stops');
    ok($('.pp-guest-note') && $('.pp-guest-note').offsetParent, 'tour: guests are told their trip stays in this browser');
    await until(() => $$('.pp-leader').length >= 3, 'leaderboard with demo singers');
    ok(true, 'tour: leaderboard shows the demo singers');
    $$('.pp-node.locked')[0].dispatchEvent(new MouseEvent('click', { bubbles: true }));
    await until(() => /still ahead/.test(document.body.textContent), 'locked toast');
    ok(true, 'tour: a locked stop says it is still ahead');
    $('.pp-node.current').dispatchEvent(new MouseEvent('click', { bubbles: true }));
    await until(() => $('.pp-levelcard'), 'level card');
    ok(/stop 1 of 5/.test($('.pp-levelcard').textContent), 'tour: a stop opens its card');
    window.PP.test.auto = true; window.PP.test.speed = 2.5;
    await click('.pp-levelcard .anvil-role-btn-primary button');
    await until(() => $('.pp-voicepick'), 'voice pick dialog', 30000);
    ok(true, 'play: asks where your voice sits before the first song');
    await click('.pp-voicepick button', 'Higher voice');

    // ---- the stage: lessons, then singing (a simulated singer), then the results
    const end = Date.now() + 120000;
    while (!$('.pp-results') && Date.now() < end) {
      const got = byText('.pp-lesson button', 'Got it');
      if (got && got.offsetParent) got.click();
      await sleep(250);
    }
    ok($('.pp-results'), 'play: the stop runs to the results');
    ok(/Showstopper|Bravo|You made it/.test($('.pp-results').textContent), 'results: stars for good singing');
    ok(/Badge: First note/.test($('.pp-results').textContent), 'results: the First note badge');
    await click('.pp-results button', 'Map');
    await until(() => location.hash === '#tour' && window.UI_READY && $('.pp-node.done'), 'back on the map', 30000);
    ok(/[1-9]/.test($('.ppn-nums').textContent), 'tour: stars counted, stop 1 done');
    window.PP.test.auto = false; window.PP.test.speed = 1;

    // ---- songbook
    await page('#songs', () => $$('.pp-song').length === 13, 'songbook');
    ok(true, 'songs: 13 songs');
    await click('.ui-seg button', 'Hard');
    await until(() => $$('.pp-song').length > 0 && $$('.pp-song').length < 13, 'hard filter');
    ok(true, 'songs: the level filter works');

    // ---- practice room (the fake microphone)
    await page('#practice/range', () => byText('button', 'Start the two-minute check'), 'practice');
    await click('button', 'Start the two-minute check');
    await until(() => $('.ppn-range canvas'), 'microphone on', 20000);
    ok(true, 'practice: the range check starts');

    // ---- your voice
    await page('#voice', () => $$('.pp-outfit').length === 9, 'voice');
    ok($$('.pp-badge:not(.locked)').length >= 1 && $$('.pp-postcard').length === 8, 'voice: badges earned, 8 postcards');
    ok(/Mezzo|Alto|Soprano|Tenor/.test($('.pp-voice-card').textContent), 'voice: voice type from the preset');

    // ---- sign up: the guest trip comes along
    await page('#auth/signup', () => $$('.au-card input').length >= 3, 'sign-up');
    await until(() => $$('.au-card input[type=password]').length && $$('.au-card input').filter((i) => i.offsetParent).length >= 3, 'sign-up form');
    const inputs = $$('.au-card input[type=text], .au-card input[type=email], .au-card input[type=password]').filter((i) => i.offsetParent);
    type(inputs[0], 'Flow Tester'); type(inputs[1], 'flow' + Date.now() + '@example.com'); type(inputs[2], 'Hb-' + Math.random().toString(36).slice(2) + '-Kq7');
    const tick = $('.au-card input[type=checkbox]');
    if (tick && !tick.checked) tick.click();
    await click('.anvil-role-btn-block button', 'Create account');
    await until(() => location.hash === '#tour' && window.UI_READY && $$('.pp-node').length >= 5, 'signed in on the map', 40000);
    ok($('.pp-node.done'), 'sign-up: the guest trip moved into the account');
    ok($('.anvil-role-avatar button') && /FT/.test($('.anvil-role-avatar button').textContent), 'header: account button with initials');
    await page('#voice', () => $$('.pp-outfit').length === 9, 'voice (member)');
    ok($$('.pp-settings input[type=checkbox]').length === 4, 'voice: quiet house, breaks, octaves and the leaderboard');
    $$('.pp-settings input[type=checkbox]')[0].click();
    await until(() => /Saved/.test(document.body.textContent), 'setting saved');
    ok(true, 'voice: settings save');

    // ---- profile: change the name
    await page('#profile', () => $('.pf-grid'), 'profile');
    type($('.pf-grid input'), 'Flow Tester Two');
    await click('.pf-grid .anvil-role-btn-primary button', 'Save');
    await until(() => /Flow Tester Two/.test($('.pf-head').textContent), 'name saved');
    ok(true, 'profile: name saved');

    // ---- light / dark switch in the account menu
    await click('.anvil-role-avatar button');
    await click('.ui-menu .ui-seg button', 'Dark');
    ok(document.documentElement.classList.contains('ui-dark'), 'menu: Dark switches the theme');
    await click('.ui-menu .ui-seg button', 'Auto');

    // ---- sign out
    await click('.ui-menu button', 'Sign out');
    await until(() => location.hash === '#landing' && window.UI_READY && $('.ui-header .ui-btn.primary'), 'signed out');
    ok(true, 'sign out: back to the landing page as a visitor');

    say('PASSED');
    return { ok: true, log: log };
  } catch (e) {
    say(String(e && e.message || e));
    return { ok: false, log: log };
  }
})();
