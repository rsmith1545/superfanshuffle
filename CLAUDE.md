# Project Memory — Rose / Hutch Design (Russell Smith)

Auto-read by Cowork/Claude when working in a folder containing this file. Captures context
for two sister products so any new session (laptop or desktop) picks up without re-explaining.
Keep it updated + re-commit to both repos as things change.

Git identity for commits: user.name "Rose", user.email "accounting@hutch-design.com".
GitHub owner (personal, not an org): **rsmith1545**.
Deploy = `git push` to `main` (GitHub Pages auto-builds ~30–60s).
If a Pages "deploy" step fails ("try again later") it's a transient GitHub hiccup — re-push or
Re-run failed jobs (an empty commit re-triggers).

### DEPLOYING FROM A CLOUD COWORK SESSION — read this before promising a push (Aug 16 2026)
**A cloud Cowork session CANNOT push. Do not ask the user for a PAT — it cannot help.**
The sandbox egress proxy refuses the repo before credentials are ever considered:
> `access denied by the git proxy: rsmith1545/superfanshuffle is not in this session's`
> `authorized repository set ... To fix, add the repository to the session's sources.`
Same 403 for crownyourchampion. `api.github.com` root answers 200 but every `/repos/...`
path is intercepted too, so the REST API is not a side door. There is no `add_repo` tool
exposed in Cowork. Reads (`git ls-remote`, `git fetch`, `git clone`) DO work — which is how
you verify what is actually live. Claude Code on the web (claude.ai/code) is the surface that
can push; Cowork is not.

**THE WORKFLOW (set up Aug 16 2026, works — first deploy 827355f → e9252e4):**
1. Claude writes the finished files into `Crown Your Champion\_sfs-outbox\` over the
   desktop bridge (SendUserFile → device_commit_files).
2. Optionally writes a one-line commit message to `_sfs-outbox\_message.txt`.
3. **The user double-clicks `_sfs-outbox\SFS-DEPLOY.bat`.** That is the whole handoff.
4. Claude verifies with `git ls-remote` / `git fetch` + md5 compare against its local copy.

What the .bat does: finds git (PATH / Program Files / GitHub Desktop's bundled copy) →
clones to **`C:\Users\rsmit\sfs-repo`** on first run → `fetch` + `reset --hard origin/main`
+ `clean -fd` every run (so the clone CANNOT drift) → copies every outbox file except
`SFS-DEPLOY.bat` / `README-DEPLOY.md` / `_message.txt` → commit → push → moves what shipped
into `_sfs-outbox\_sent\` → prints the new build tag. Refuses to make an empty commit.

- **The clone is at `C:\Users\rsmit\sfs-repo`, deliberately OUTSIDE Google Drive/OneDrive.**
  `Crown Your Champion` is Drive-synced (it has a `.tmp.driveupload`) and half-written files
  are what corrupted sandbox reads in earlier sessions. Never move the clone into a synced tree.
- **Auth = Git Credential Manager → "Browser"**, not a token. The user signs in at GitHub once;
  Windows remembers it. Never accept a pasted PAT — it cannot work from here anyway, and it
  lands in the chat log. (Two PATs were pasted July/Aug 2026 and never transmitted; both
  should be treated as burned and revoked.)
- The .bat window closing without output usually just means it FINISHED. Verify at the remote,
  not by asking the user what he saw.
- **THE .BAT AND THE DIRECT-CLONE WORKFLOW CONFLICT. Know which one is in play.** Rose now edits,
  commits and pushes from `C:\Users\rsmit\sfs-repo` directly, and Claude writes into that clone over
  the bridge. `SFS-DEPLOY.bat` still does `reset --hard origin/main` + `clean -fd` on every run, so
  **running the .bat destroys any uncommitted work sitting in the clone.** Treat the outbox path as
  the stale one. Commit in the clone before anyone touches the .bat.
- **Every git command run over the bridge leaves lock files that cannot be deleted.** `device_bash`
  has no delete permission, so `git commit` ends with `warning: unable to unlink .git/HEAD.lock`
  and `.git/objects/maintenance.lock`. They are harmless until the NEXT git command, which fails with
  "File exists" — including Rose's own push. **Sweep them after every commit**: `mv` each to a new
  name directly under `.git` (never under `.git/refs`). The permanent fix is granting delete
  permission on the clone; offered three times, never answered.
- Confirmed again Dec 2026: `git push` from a cloud session returns *"Cowork blocked this request:
  only git clone, git fetch and plain downloads from GitHub work here, not git push"* + HTTP 403.
  **Claude commits. Rose pushes.** Say so plainly at the end of a build instead of implying it shipped.

**DEAD PATHS — do not use:**
- `_deploy-v172\` — the old manual GitHub-web-upload folder. Superseded.
- `SuperFanShuffle-github\` — ~40 commits stale (its index.html is 71KB vs the live 193KB),
  never fetched, its "uncommitted changes" are pure CRLF churn. Do not push from it.

------------------------------------------------------------
## Product 1 — Crown Your Champion (CYC)  [MATURE / LIVE]
------------------------------------------------------------
- Live: https://crownyourchampion.com · Repo: rsmith1545/crownyourchampion (GitHub Pages)
- Static PWA of 64-song music-bracket tournaments. Backend = Firebase Firestore + GA4.
- Identity: gold-on-dark, regal (distinct from SFS's neon).
- Status: **49 brackets live** (32 hand-built + 17 generated). Album vote = **49/49**.
  Previews baked from iTunes (permanent audio-ssl.itunes.apple.com m4a URLs; Deezer expires — never use).
- Note: CYC hub PWA manifest_hub.json has scope "/" — it claims the whole origin, which is why
  a second PWA can't install separately under crownyourchampion.com (the reason SFS got its own domain).

### CYC data model — the traps (learned the hard way, July 17 2026)
- **roster.json is the source of truth (49)** but every bracket page embeds a COPY as
  `var CYC_ROSTER`. It feeds `cycNextData()` = the post-crown "What's Next?" pick, NOT the
  All-Brackets menu (that's 49 hardcoded `.qm-chip`s on every page — it was never broken).
  Adding a bracket = re-sync the embedded copy or new brackets never get suggested. Will drift
  again; the durable fix is fetching roster.json at runtime.
- **17 older bracket pages have NO CYC_ROSTER.** They use a hardcoded `NEXT = {picks:[...]}` with
  2 hand-picked neighbours (rhcp → Foo, Pearl Jam). Editorial, not stale. They'll never suggest a
  new bracket — decide separately.
- **`pick()` reads `innerText`** to advance a winner and writes it to the next slot AND Firebase.
  Any CSS that changes rendered text (clamp/truncate) risks writing a TRUNCATED title to real data.
  Verified: `-webkit-line-clamp` does NOT change innerText. Still — test before shipping.
- **The title CANNOT be wrapped in a span.** `pick()` does `target.innerText = text`, which replaces
  the target's children with a bare text node — any wrapper dies on the first advance, precisely in
  the R2/Final-Four boxes that overflow.
- **`.round-col` is `justify-content:space-around`** → gaps are LEFTOVER space. Oversized boxes eat
  them. "Round 2 has no gap" is a SYMPTOM of box overflow, not its own bug.
- **Region panels** are `.venue-gorge/spac/westpalm/camden` — DMB venue names on all 49, because
  everything was cloned from the DMB template. They are decoration with NO meaning (chips are all
  gold; there is no legend). Now uniform `rgba(56,96,72,.46)` ("Oyster Bay", renders #16242a) on 48.
  **DMB is deliberately excluded** — its panels are real venue PHOTOS (bg-gorge.jpg etc). Its regions
  ARE those venues. Don't flatten it.
- **Two `</head>` in bracket pages** (one inside a JS string). Inject late CSS as a
  `<style id="cyc-*">` after the last `</style>` — the file's own convention.
- **Blurbs must never mention seeding/streams.** Rose killed it ("streamed by who? not our
  audience"). A 2-line clamp was HIDING the tail on 30 of 51 homepage tiles; widening to 3 lines
  re-exposed it. All 51 cleaned July 17.

------------------------------------------------------------
## Product 2 — SuperFan Shuffle (SFS)  [ACTIVE BUILD]
------------------------------------------------------------
- Live: https://superfanshuffle.com · Repo: **rsmith1545/superfanshuffle** (GitHub Pages, OWN origin)
  · Domain via Namecheap DNS (apex A-records to GitHub Pages 185.199.108-111.153, www CNAME→rsmith1545.github.io).
- Install-to-play PWA "Heads Up"-style music party game. Phone on forehead: tilt DOWN = correct
  (green), tilt UP = pass (orange).
- Identity (LOCKED): NEON nightlife. Deep purple base, cyan + magenta neon. Logo two-tone
  "SUPERFAN"(cyan)/"SHUFFLE"(magenta) in a neon-tube frame. Tagline "Face the Music."
  Fonts: **Bebas Neue** (display) + **Barlow** (body). Western/gunslinger theme RETIRED.

### File structure (repo root = superfanshuffle.com root)
- index.html = neon STORE / home (domain opens here). play.html = the tilt game.
- manifest.webmanifest (display: fullscreen), sw.js (v3, network-first for docs + only caches OK responses so a bad deploy can't
  white-screen the app; page updates show on relaunch), icon-192/512/512-maskable + apple-touch-icon (neon vinyl), CNAME, .nojekyll.
- Local ready copy also in this folder: ./SuperFanShuffle-site/ . CLAUDE.md committed to BOTH repos.

### Product model (UPDATED per home-screen spec July 2026 — retires the old 4-games/tiered model)
- **Vault = an artist** (Taylor Swift, Gracie Abrams…). SFS is **ONE mixed game per vault** —
  songs + lyrics + lore all shuffled together (NOT 4 separate games; don't count/​reveal modes).
- Monetization: **5 free questions, then $0.99 to unlock the rest.** This is the **inherited default
  behavior of the vault template** (not a per-vault toggle) — any artist added to Firebase later
  auto-inherits it. IP-safe: never plays copyrighted audio / never shows a continuous lyric run.
- **NO counts anywhere on tiles** (no "Vol. 1", no "X / 250 shuffled", no "4 games inside", no pool
  size). A ceiling disappoints; only the free-preview FLOOR is allowed — the "5-question taste" pill.
- Keep free/seasonal tiles + the "3 days left" FOMO badge (the acquisition engine).
- **Editions** = top-tab filter: **Music · Film & TV · Sports** (TV folded into Film & TV). Music is the
  only live edition; Film&TV + Sports are **hidden behind a server-side Firebase flag** (editions.<id>.enabled),
  GENERIC non-IP placeholders only. Sports gets one LIVE free seed: **"The '85 Shuffle"**. DEV_PREVIEW=true
  renders the hidden tabs during build; set false for prod.
- **Per-edition ACCENT tint** (glows only, chrome stays dark, NEVER aqua=nav): Music=purple, Film&TV=gold/amber,
  Sports=yellow-orange. Chrome = dark header + dark bottom bar framing a **lighter-purple content zone**.
- **No "X days left" countdown** for now (no rotation calendar yet) — free tiles show just "FREE".
- **MUSIC PAGE STRUCTURE (Nov 11 2026 — replaces the old category-shelf order).** The standalone
  "Party Vaults" shelf is RETIRED. It was five artist vaults plus one party vault, which made it a
  second Featured row rather than a category, and it pushed every genre below the fold. Order is now:
  **Featured of the Week → Legends · Name the Artist → genre sections.**
  Genre order: **Pop · Country · Alt & Hard Rock · Classic Rock · Folk · Jam · Indie · Hip-Hop.**
  Hip-Hop is last only because it holds two vaults; promote it the day it is built out.
  **Every genre section = ONE heading over TWO rows**: row 1 = the greatest-hits / party decks
  (`GENRE_VAULTS[cat]`), row 2 = the artist vaults (`v.cat===cat`, order = order in VAULTS).
  No sub-labels on the rows; See All still appears on whichever row passes nine.
  Legends is its own section rather than a row inside a genre because it is a different GAME (name
  the artist, not the song) and Music Legends spans every genre, so no one section can hold it.
  `GENRE_VAULTS` / `LEGENDS_ROW` may name decks that do not exist yet — an id with no VAULTS entry,
  no `art-<id>.jpg` or `vaultLive()===false` drops out silently, so the map is also the build list.
  **`soon:1` = wired but dataless (Nov 11 2026).** All thirteen party-vault posters are in the repo
  as `art-<id>.jpg` 900×1200, every vault row and ART entry exists, and `music-decks.json` has an
  empty `{standard:[],deluxe:[]}` stub for each. Each row carries **`soon:1`**, and `vaultLive()` is
  the single gate that hides it — shelf, search, My Vaults, everywhere. **Shipping a deck = paste the
  cards into music-decks.json and delete ` soon:1,` from that one VAULTS row. Nothing else changes.**
  NEVER drop the flag before the deck has cards: the tile would open an empty vault, which is worse
  than no tile at all.
  LIVE today (Dec 18 2026): `grunge90s` (437 std / 215 dlx), `musiclegends` (358 / 246),
  `rocklegends` (275 / 315), `countrylegends` (158 / 76), `poplegends` (105 / 128).
  Still `soon:1` — 17 rows: jayz, wutang, hiphoplegends, poppunk, classicpop, newpop, y2kpop,
  popgold, onehitwonders, countrygold, newboots, honkytonk, hairbands, classicrock,
  britishinvasion, yachtrock, hiphop.
  **`oldschoolhiphop` was a DANGLING ID and is gone (v482).** It appeared exactly once in the whole
  file — in GENRE_VAULTS — with no VAULTS row, no deck and no poster, so the entire Hip-Hop row
  rendered nothing and had done for weeks. Nothing errors when this happens; the row is just empty.
  **Re-run the dangling-id check after editing GENRE_VAULTS or LEGENDS_ROW**: every id in those maps
  must have a VAULTS row. Replaced by the new `hiphop` party vault (poster, card art, accent
  `#C9A227`, sample cards, genre row — deck still to come).
  **HIP-HOP SPLITS BY AUDIENCE, NOT BY SOUND (decided Dec 18 2026).** Row 1 held one tile and
  looked lonely. Several fixes were talked through and rejected, and the reasoning is worth keeping
  because each one will come back otherwise:
    - *Move Beyonce and Rihanna out of Pop.* NO, and never. Rose: "they belong in pop and when you
      lead with a hip Hop artist or them it sends the wrong message." The first tile in a row is what
      the row MEANS.
    - *Slice by era, the way Pop and Country are.* Rejected on the music: Classic Pop / Y2K Pop / New
      Pop genuinely sound like three different games, and hip-hop is far more continuous. Rose: "Pop
      and country changed their style to necessitate different vaults. Hip hop not as drastically."
    - *East Coast vs West Coast.* Good theme, dead as a product - Rose: "why would someone want to
      buy only east coast or west lol." Survives only as ONE vault holding both, where the rivalry is
      the purchase.
    - *Gangsta Rap.* The name that actually sells, and the one piece of copy SFS writes itself. The
      CARDS were never the issue - song titles are exempt (see ALCOHOL) and the catalogue is already
      spicier. The vault NAME is what sits on a shelf beside 1st Grade.
    - *Label vaults - Bad Boy, Death Row, Motown, Stax.* Rejected outright. An artist's name
      identifies a SUBJECT; a label's name identifies a BUSINESS, and its trademark is in this exact
      market. "Eminem Trivia" reads as about him; "Bad Boy Trivia" reads as from them. Bad Boy also
      collides with the 74-card biggie vault, which holds most of its canon.
  **THE ANSWER: two vaults, GOLDEN AGE and HIP HOP NOW.** Era after all, but on the audience
  argument rather than the sound one - the people who bought Ready to Die are a generation older than
  the Drake and Kendrick room. Tiers do not fix this, because a buyer picks a vault by its TITLE and
  never sees a tier. One tile called Hip Hop makes a 25-year-old assume it is their parents' and a
  48-year-old assume it is Drake. The overlap is only the monuments - Juicy, California Love, Lose
  Yourself, Alright - and a deck lives past its first twenty cards.
  **RESOLVED Dec 19 2026: the existing `hiphop` vault becomes HIP HOP GOLD, same poster.** That
  makes the row Hip Hop Gold / Classic Hip Hop / Hip Hop Now - the Country shape exactly (Country
  Gold / Honky Tonk / New Boots), with Gold doing what it does everywhere else: the greats across
  all eras, above the two era vaults. Classic Hip Hop is '80s-'90s-'00s and Hip Hop Now is 2010s and
  beyond, so nothing is homeless and the two posters already state their own boundaries.
  THE ID STAYS `hiphop`. Renaming it to `hiphopgold` would mean renaming art-hiphop.jpg and
  card-hiphop.jpg and editing five maps for no gain; ids already diverge from names elsewhere
  (`grunge90s` is "90s Alternative & Grunge", `ate` is "The Airborne Toxic Event").
  Its LEGDATA row needs no change: the blurb already says "four decades of hip hop on shuffle" and
  the three sample cards are deliberately one per era - Big Poppa 1994, Lose Yourself 2002, Hotline
  Bling 2015 - which is exactly what a Gold vault should show.
  RESOLVED same night: Rose made a new poster whose lockup reads HIP HOP GOLD, so name and art
  agree. Roster spans both eras - Eminem, Jay-Z, 2Pac, Biggie, Wu-Tang, Nas, Dr. Dre, Kanye, Drake,
  Kendrick, Travis Scott - which is what an umbrella above two era vaults should show.
  NOTE for the shelf: Gold and Classic are the two posters that can be confused at tile size. Both
  are warm, both put a boombox bottom-left and a cream roster panel right. Defensible, since they
  are the two historical vaults and Hip Hop Now is correctly the outsider, but if they ever need
  separating, moving the boombox is the one change that does it.
  The old note, for the record: what happens to the existing `hiphop` vault. Its poster is explicitly the all-eras one
  (it lists Eminem, Jay-Z, Biggie, Wu-Tang, Drake, Nas, Kanye, Dr. Dre) and its sample cards are one
  per era by design - Big Poppa 1994, Lose Yourself 2002, Hotline Bling 2015. It either becomes the
  umbrella above the two, making a three-tile row like Country and Alt & Grunge, or the two replace
  it, in which case the poster and card art are already built and want re-lettering.
  **Folk is NOT spent.** Rose: "not true - we only included a few folk songs." Rock Legends is a
  name-the-ARTIST deck, so having Dylan and Simon & Garfunkel in it leaves their song catalogues
  entirely untouched — nine canonical folk songs checked, zero in any catalogue. Folk alone is only
  55–70 songs so it folds in; Indie is ~440 generous / 200–250 strict and Singer-Songwriter ~325–400,
  which is why those two are the real candidates for the empty Folk/Jam/Indie row.
  **Poster source of truth:** `Crown Your Champion\2. Logos\0. Album  & Poster Art\1. Music\Poster Art\Party Vaults`
  (tiles, 1086×1448) with the in-game backgrounds in the `Card Art` folder beside it.
- **Nav:** bottom tabs = **Play · Explore · My Vaults** (Play=home, default; active tab glows aqua). Editions =
  top tabs inside Play. Never ship "Home/Store/My Brackets". Pin **Free This Week** at top of each edition.
- Charts (Music): Featured of the Week, Top in Pop / Rock / Hip-Hop.

### Current state (deployed + working)
- PWA installs cleanly on Android (own origin). Store: neon vault tiles (vinyl aesthetic),
  edition top-tabs (Music live; Movies/TV placeholder, flag-gated), pinned Free strip, bottom nav
  (My Vaults / Store), Install button + iOS hint. Free vaults direct-launch the 5-question taste;
  paid vaults open a sheet: "Play 5 free" + "Unlock the full vault · $0.99". No counts shown anywhere.
- Tilt mechanic PROVEN on Android (accelerationIncludingGravity.z, orientation-agnostic).
  Direction is platform-aware: `DOWN_IS_GOOD = IS_IOS ? 1 : -1` (Android confirmed -1; iOS is a
  best-guess +1, flip that one value if reversed on a real iPhone).
- Game flow: Ready waits for portrait→landscape → pulsing "TIME TO FACE THE MUSIC" (fanfare) →
  pulsing 3-2-1 → the WHOLE rounded card SPRINGS in (translateX overshoot / spring); text is STATIC.
  Correct = bright-green card + glow (hero) + bell; Pass = orange + buzz; last-10s clock pulses +
  tick-tocks; buzzer → red "TIME'S UP" card → recap. Distinct Web-Audio sounds (no files):
  bell/pass-womp/countdown-beep/fanfare/clock-tick/buzzer.
- Visual: colored ROUNDED card floating on BLACK (black margin all sides), thick white/neon border.
- Fullscreen: manifest display:fullscreen PLUS `goFullscreen()` requestFullscreen on first tap
  (store) and Play tap (game) → hides Android status + nav bars. Landscape locked during play via
  screen.orientation.lock (installed PWA) with a CSS fallback (force-render landscape when portrait);
  released at the report card.
- Haptics: `buzz()` helper with beefed-up patterns (correct double-buzz, pass solid, time's-up alarm).
- ALL 4 "Try 5 free" currently launch the SAME generic tilt demo (placeholder songs). The 4 modes
  and real per-vault content are NOT built yet.

### iOS / cross-platform notes (tested on a real iPhone — updated July 5 2026)
- **Tilt:** direction sign may be reversed vs Android — DOWN_IS_GOOD set to +1 for iOS as a guess; confirm on device.
- **Fake-landscape rotation (iOS PWA):** an installed iOS PWA never physically rotates, so during play we rotate the
  content in CSS. As of the July 2026 fix the rotation lives on an OUTER `#stage` wrapper while the card's spring
  animation stays on `#app`. Previously BOTH were on `#app` and the transforms fought each other — that is what made
  the game card off-center with no margins. Countdown / "Face the Music" screens now also get `lock-ls` so the whole
  play flow is consistently landscape (not just the game). `#score`/`#hint` are position:absolute so they rotate with
  the panel. Android uses REAL rotation (the @media(orientation:portrait) rule just doesn't apply there).
- **Status bar CANNOT be hidden on iPhone** (Apple limit). iOS has no Fullscreen API — goFullscreen() no-ops on iPhone
  (works on Android). Because the iOS PWA stays physically portrait during play, the real status bar sits at the physical
  top and shows even in the rotated game (it does NOT auto-hide — the device isn't truly landscape). On the web the best
  we can do is black-translucent so the clock floats on black. TRUE fullscreen requires the native wrapper (see below).
- **Audio + iOS silent switch:** Web Audio is muted by the ring/silent switch. `unlockAudio()` (play.html) plays a
  near-silent looping media element on the Tap-to-Play / Play Again tap to shift the audio session to "playback" so the
  synth sounds come through. Best-effort — also tell users to check the physical ring switch.
- **Haptics:** iOS Safari IGNORES navigator.vibrate entirely — buzz() does nothing on the iPhone web build. Real haptics
  only come from the native wrapper.
- **Motion permission:** iOS requires the DeviceMotion/Orientation grant per fresh launch (security) — no web way to make
  it permanent. Guarded so it prompts once per session, not per round.
- **Screen sleep:** Wake Lock API (navigator.wakeLock) holds the screen on during a round (Android + iOS 16.4+),
  re-acquired on return to foreground, released at game end.

### SFS rank palette (LOCKED — July 18 2026) + icon system
- Vault tiles carry a RANK COLOR (most-played carousel position 1–10):
  1 Gold #C99E4A · 2 Silver #C4C8CC · 3 Bronze #A87042 · 4 Teal #36B0AC · 5 Crimson #C43E3E ·
  6 Coral #E07A5F · 7 Forest #5B8A5B · 8 Sky #7FB3D5 · 9 White #F4F4F6 · 10 Blush #D9A3B3
- Ranks 1–3 = the podium: labeled GOLD/SILVER/BRONZE VAULT. Ranks 4–10 all say SUPERFAN VAULT —
  the color alone carries position.
- **NAVY IS BANNED** — tested 1.1:1 contrast against the purple body, invisible. Its removal is why
  Blush holds rank 10 (Sky is rank 8). Never reintroduce it.
- Crimson (5) and Forest (7) are the weakest on dark backgrounds — check them in every render review.
- Hex codes are for Cowork/CSS only. Gemini image prompts use DESCRIPTIVE words ("trophy gold,
  brushed metallic") — it won't obey hex.
- Brand colors are SEPARATE from the rank palette: cyan/aqua = SUPERFAN (nav, brand, active states,
  scrubber); magenta = SHUFFLE (action, FREE/FOMO badges, urgency). Never use aqua as a rank tint.
- **Icon system by artist era** (each icon rendered in all 10 rank colors):
  Records = 60s/70s (Logos/Icons/Record/cut — DONE, look good; rank color goes in the center label).
  Tapes = 80s (Logos/Icons/Casesette Tape). CDs = 90s/00s (Logos/Icons/CD SFS; working folder
  "SFS CD Test" in the main CYC folder). Stream = anything later (uses "SFS Vault Card" in main CYC folder).

### STANDING RULES — SFS regressions that keep coming back (DO NOT reintroduce)
- **Play tiles NEVER show rank numerals.** The Netflix-style numeral belongs only to a deliberately
  ranked carousel — it must never appear on the Play/home shelves. The numbered `rankTile`/`rankedShelf`
  helpers + the `.rank .num` CSS were DELETED (Aug 2026) so numerals can't sneak back. If a numbered row
  is ever wanted again, build it as its own opt-in function; do not restore `.rank .num` globally.
- **Every ACTIVE vault must have an `art-<id>.jpg` (900×1200) AND an entry in the `ART` map.** A missing
  file makes `coverHTML`/`flipFront`/`v5poster` fall back to an ugly TEXT placeholder (the "Grateful Dead
  bug"). When adding/renaming a vault, add its poster in the same commit. Fixed Aug 2026: gratefuldead,
  hendrix, codyjohnson, laineywilson (newpopqueens is a collection with no dedicated poster → intentional
  text fallback). Similar-artist tiles on the report card also pull `art-<id>.jpg`, so any vault used as a
  cross-sell needs art too.
- **ART IS TWO THINGS: THE FILE AND THE MAP ENTRY. Shipping one without the other is silent.**
  This is the single most repeated bug in the project and it has now bitten four times.
  - Poster: needs `art-<id>.jpg` **and** an `ART[id]` entry, or you get the text placeholder.
  - Card art: needs `card-<id>.jpg` **and** a `CARDART[id]` entry. **`CARDART[v.id]` is the GATE** —
    `openVault` reads `fan = CARDART[v.id] ? …fan… : ''` in the film branch, so with no entry the
    vault's whole three-card sample fan does not render at all. Nothing errors. Nothing logs.
  - Caught Pop Punk (Dec 17), then **eight Film & TV vaults at once (v486, Dec 18)**: gr_actors,
    gr_movieactors, gr_tvactors, gr_movies, gr_tv, tv_drama, tv_action, tv_crime all had finished,
    correctly-sized card art **committed in the repo** and no entry. Rose found it by eye.
  - **The check is both directions.** "Every CARDART entry has its file" passes while eight files
    sit unused. Run it the other way too: every `card-*.jpg` in the repo should have an entry.
  - `CARDART[id].o` is an ACCENT colour, not the average of the art, and `ARTCOLOR[id]` OVERRIDES it
    (see `artistColor()`), so on any vault with an ARTCOLOR row the `o` value is inert — set it to the
    same accent so the two cannot disagree. `l:1` means light art / dark type; omit it for dark art.
  - `CARDART` lives in **index.html only**. `play.html` does not read it, so this is a vault-sheet
    bug class, never a gameplay one.

### CARD GRADING — the rules Rose has had to restate more than once (Dec 15 2026)

Written down because they kept regressing. Everything in CLAUDE.md held across a long session;
everything that lived only in chat came back wrong. These are Rose's rulings, in her words where
quoted.

- **No percentages. Ever.** "There is no percentage of what is easy versus medium versus hard —
  it is all based on the quality of the clues." And: "If something is easy it's easy no matter how
  many there are." A vault's split is whatever the clues produce. 1st Grade grading out at 153/30/7
  is CORRECT, not lopsided — a first-grade word list IS mostly easy.
  The ONE exception is the MUSIC artist vaults, which carry percentages on purpose because they come
  from Crown Your Champion's ranked top 64 → 75 standard. Film, family and sports do not.
- **Tier it, don't cut it.** A card that is hard to clue is an EXPERT card, not a deleted one.
  Rose on the football formations: "Keep both, tier them." On Flank Steak: "I'd keep flank — and expert."
  Difficulty is the instrument; the scissors are not.
- **The only legitimate cut is two cards that are the SAME OBJECT.** String Cheese = Cheese Stick.
  Logger = Lumberjack. Medal Play = Stroke Play. Not "they're similar" — "they are the same thing
  entered twice." 186 cards were once cut as "sibling collisions"; 182 came back.
- **The test is what you can SEE, not what you'd have to say.** Rose, on three milkshake cards:
  "The clue giver just has to say — ok, what type: white for vanilla, brown for choc, pink for straw."
  Colour, shape and texture are all legitimate separators. The F1 tyre compounds are colour-coded on
  the sidewall; the eight MMA kicks are eight different motions you can mime.
- **The GENERIC card is the weak half of a pair, not the specific one.** Chocolate Chip Cookie has
  brown dots; bare "Cookie" has no visual signature at all.
- **The card is a WORD, not a career.** How many people hold the job is irrelevant — nobody is hiring
  off these cards. Jockey stays (rare job, universal word). Arborist goes: "no one calls a tree
  service an arborist."
- **Does anyone actually say it?** Exterminator not Pest Controller. Earmuffs not Ear Defenders.
  Safety vest not High-Vis Vest. British and trade-jargon names fail even when the thing is vital.
- **A card name must stand alone.** If you need to already know the job to parse the name, rename it.
  "Whites" → "Chef's Whites". "Red Nose" → "Clown Nose" (Rose: "I had no idea what it meant").
  House convention is the owner attached: Chef's Hat, Chef's Knife, Nurse's Cap, Judge's Robe.
  Disambiguate with a PARENTHETICAL — Admiral (NAVY), General (Military), Streamer (Online) — which
  renders as the subline. Never a slash: "Pest Control / Exterminator" prints the slash literally.
- **WORKPLACE = the canonical answer to "where does a ___ work?"** Not a place the job puts you.
  A pilot's workplace is the airport, not the cockpit. A firefighter's is the firehouse, not the fire
  tower. Cut on these grounds: Cockpit, Control Tower, Fire Tower, Aircraft Carrier, Submarine, Foxhole,
  Barracks, Boot Camp, Lighthouse (nobody has worked in one for decades), Oval Office (one specific
  room, not a type), Cubicle (where you sit), Studio (ambiguous — art? recording? TV? yoga?).
- **Supporting categories must be OBVIOUS AND VITAL** — but vital to a KIND of work, not one job.
  Rose: "Professions don't have obvious gear." A suit is the uniform of white-collar work even though
  28 jobs share it. Without this the GEAR category becomes a dressing-up box: brilliant on the 2% of
  jobs with costumes, empty for the office.
- **Don't pad.** Rose: "I just want to be careful that we are not making this into an all-sizes-fits-all
  by throwing in things when not needed." The test is "does this fill a hole," not "could this exist."
  But picturesque-and-empty goes while unglamorous-and-staffed stays: Lighthouse out, Call Center in.
- **Look for the lopsided cluster, not the single missing card.** Count the jobs, tools and gear in a
  theme, then count the places. Medical scored 15/12/5 against 4 workplaces — three of which were the
  same building. That ratio found Doctor's Office. The same test found Computer: 17 desk jobs in the
  vault and not one computer, while Typewriter, Card Catalog, Dewey Decimal and Abacus were all in.

- **SCOPE IS A RULING, NOT A SUGGESTION — and it survives the next category.** `fam_sportswords` is
  deliberately about **games kids play**, not the sport as a subject. Rose: "we wanted to mkae this
  about games that kids play. not about the sports totality," then narrower still: "some are gmes but
  not really sports. they are playground activities." The surviving test is **"is it a form of a
  sport"** — which keeps Little League, Wiffle Ball and Street Hockey and drops Tag, Hopscotch and
  the rest of the playground. A gap analysis that tests 127 candidates and finds 125 "missing" has
  usually found the scope line, not a hole. 74 proposed adds became 66 because Cannonball, Belly
  Flop, Doggy Paddle and Deep End were "cheap" (Rose's word) — they are to swimming exactly what Tag
  is to sports, and they were proposed two categories after she set the rule.
- Real gaps that DID survive the test, still unapplied: the whole backyard/lawn family is absent
  (12 of 13 — only Badminton is in); **Bowling exists as a sport NAME with zero vocabulary and no
  BOWLING category**; ARCHERY has one card (Quiver, the obscure one); Uneven Bars missing while
  Parallel Bars is in. Cleanup candidates offered and undecided, all failing the generic-half rule:
  Ball, Shot, Center, Forward, Cross, Cap.

### ALCOHOL — artwork and cards (Dec 17 2026)

- **No alcohol in poster or card artwork.** Rose removed it by hand once already — "we went through
  the posters to remove alcohol" — so this is a standing BRAND decision, not an App Store compliance
  question. It stands whatever the age rating says. Keep the two separate: the rating argument
  collapses (see the last bullet), and if they are bundled it takes the artwork rule down with it.
- **THE TEST IS A LABEL, A BRAND, OR A BAR.** Not a bottle. Not amber liquid. An unlabelled bottle or
  an unlabelled glass is set dressing — a viewer reads it as a drink, not as alcohol.
- **GENRE IS NOT EVIDENCE. This is the trap, and it caught BOTH calls made on Dec 17.** Two
  "violations" were found in the regenerated batch. Neither survived a zoom on the actual file:
  - **Yacht Rock** — two faceted rocks glasses, amber liquid, clear ice, beside the turntable. No
    bottle, no label, no garnish. Called whisky because yacht rock → boat → cocktail, and because a
    faceted rocks glass is how stock photos shoot a whisky. Rose: "its a brown liquid in a small cup."
    The proposed fix was to swap it for iced tea — brown liquid in a slightly taller cup. If the swap
    is invisible, there was nothing to fix. **NO CHANGE NEEDED.**
  - **Honky Tonk** — four bottles on a shelf above the upright piano, under a landscape painting:
    clear/amber, green, dark red, and one with a red foil capsule. Every one UNLABELLED. There is no
    bar in the frame; the neon is a boot, not a beer sign. Described in review as "a back-bar shelf of
    liquor bottles" — none of which is in the picture. At tile size the shelf is a few pixels, and the
    crop that "found" it was a 6x zoom on ~1% of the frame. **NO CHANGE NEEDED.**
- **Zoom on the real file before calling a violation.** Both calls above came from a crop montage read
  at a glance, then got defended with reasoning invented afterwards (an elaborate argument about
  cut-crystal glassware). Look for the label. No label, no finding.
- **What WOULD be a violation:** a readable brand, a bar or back-bar as the setting, a beer can, a
  visible pour, someone drinking. Those have exactly one reading. Coloured glass on a shelf does not.
- **Cards SFS authors keep alcohol generic and never name a brand.** St. Patrick's is the one vault
  where drinking is the holiday, and even there the cards stay generic: Irish Whiskey, Irish Cream,
  Stout — not Jameson, Baileys, Guinness. Rose asked about adding those brands Dec 17; the generic
  names already do the job, and they are the only generic-for-brand substitutions in the catalogue
  that are actually correct.
- **Song, film and TV titles are EXEMPT.** They are the real names of real works and cannot be changed.
  Audited Dec 17: 110 alcohol-referencing titles across 40 music vaults, 13 across film/TV. Authored
  family decks are essentially clean — St. Patrick's 8, plus Champagne and Mulled Wine x2. Everything
  else that matched was a false positive (Root Beer, Ginger Ale, Penne alla Vodka, Bourbon Street,
  Cotton Gin, Bartender).
- **The App Store rating is NOT a reason to change anything.** Standard tiers are 4+/9+/13+/16+/18+;
  "infrequent" alcohol references -> 13+, "frequent" -> 18+ (no 16+ stop on this question). 110
  unchangeable song titles across tens of thousands of cards is infrequent, so the honest answer gives
  13+. Ratings do not gate downloads — Ask to Buy and Screen Time do, and those fire on a 4+ app. 13+
  does close the Kids Category (bands stop at 9-11), which was never the shelf: a forehead party game
  is not a 6-8 app, and the Kids Category also bars sending personal or device info to third parties.
  Rose, correctly: nobody reads the age rating on a heads-up game. **Do not propose thinning cards to
  move the rating.** Rose: "dave matthews has a song called Rye Whiskey, plenty of songs named after
  alcochol - what then."

### THE SAMPLE FAN — the three cards above every vault sheet (Dec 17–18 2026)

The fan is the vault's promise. Whatever those three cards say, a buyer expects to find in the deck.
Before this pass most of them were lying.

- **No placeholders. Ever.** The artist branch was dealing `d.song` / `d.album` / `v.name.split(' ').pop()`
  to any vault without its own data — so Pop Gold's middle sample card literally read **"Gold"**, and
  fourteen empty party vaults advertised a Songs / Albums / Lore / Deep Cuts row on decks holding zero
  albums and zero lore. `grunge90s` is LIVE and showed the same false row. Fixed v467–v480.
- **Three maps drive it, one per edition family.** `LEGDATA` (music, keyed by vault id — `l1/p1`,
  `l2/p2`, `l3/c1`, `b` blurb, optional `cats[]`), `FAMDATA` (family), **`FILMSAMP`** (Film & TV, added
  v486 — `l1/p1`, `l2/p2`, `l3/p3`). `MUSIC_LEG` decides which music vaults get the Legends template
  at all. A vault with no row falls back to the generic fan, which is why the generic fan must never
  be good enough to leave in place.
- **Every sample name must be IN ITS OWN DECK, in the band claimed.** Verify before shipping, not
  after. Where the deck is still empty (`soon:1`), the three names become a **build obligation** —
  they must be in that deck the day it is written. This is recorded against every such LEGDATA row.
- **ONE ACT PER CARD ACROSS A ROW.** Rose: "Let's try not to use the same artist on the cards at top.
  For example only use MJ on one Vault beyoncé Madonna etc." Checked across all 28 fans — no repeats.
- **The biggest song, not the clever one.** Rose: "I would just put the biggest song by each artist."
  And on a near-miss: "hero is not a good choice... pretty generic and a bunch of people have sang a
  song with a similar word" → Vision of Love. A title that collides with three other artists' titles
  fails even if the artist is right.
- **Artist cards and song cards are DIFFERENT CURRENCIES.** Rose: "You don't have to avoid those."
  Dolly Parton being a card in Country Legends does not block *Jolene* in Country Gold — Legends is
  name-the-ARTIST, the genre vaults are name-the-SONG. Freeing that rule is what got Jolene on the row.
- **Labels: blank unless the chip is doing work.** Where the name IS the card (every genre vault,
  every Film & TV title deck) `l1/l2/l3` are empty strings and the axis — decades, usually — goes in
  the `cats[]` row underneath. Chips stay only where they describe a real split in the deck:
  Solo Artist / Band / Deep Cut on the five name-the-artist Legends, MC / Crew / Deep Cut on Hip Hop
  Legends, and **Movie / TV / Deep Cut on `gr_actors`** — the only deck holding both, which is the
  whole thing separating it from gr_movieactors and gr_tvactors.
  `cats:[]` (empty array) renders NO row — used where the chip would restate the vault name
  (grunge90s, britishinvasion). `cats` absent = the default Solo/Band/Deep Cut row.
- **Rose does not want a decade printed on the card itself** — "I wouldn't put the decade on the cards
  just the songs." The decade belongs in the cats row or nowhere.
- **Film & TV ladders by DIFFICULTY**, because those vaults show the four-tier Easy–Expert picker
  directly below the fan. One real card from each of the Easy / Medium / Hard bands. The generic film
  fan printed `v.name` as card 1, so Actors Greatest of All Time advertised *"Actors Greatest of All
  Time"* on its own sheet — that is what FILMSAMP replaced.
- **The fan must FIT, and the fix is a group scale (v466).** The fan is a fixed ~351px (124px cards at
  `translateX(±108px)`); the sheet is `viewport−32` capped at 390. At 320px it ran 15px off-screen.
  `.vkfan{transform-origin:top center}` + scale .90/.82/.72 at 420/380/340px. Verified 0px off-screen
  from 320 to 560 with card names still on one line. **Do NOT "fix" this by shrinking `.vksamp` or
  cutting the translate — that rewraps the names.** The comment in index.html says the same thing.
- Rose's screenshots were measured before acting: the sheet spans x=45–1034 of 1080, 45px left and
  46px right. It was never off-centre. The bug was clipping, not centring. **Measure the screenshot.**

### ARTWORK SPECS + THE TILE TEST (Dec 2026)

- **Posters `art-<id>.jpg` at 900×1200.** Source of truth is the `Party Vaults` folder (tiles 1086×1448)
  with in-game backgrounds in the `Card Art` folder beside it.
- **Card art `card-<id>.jpg` at 1920×810** (2.37:1). Pipeline: stage from device → centre-crop to the
  target aspect → LANCZOS resize → JPEG q88 optimize → commit with `force: true`.
- **House pattern for card art** (every one that works follows it): stage POV looking out at the crowd;
  **top half near-black and empty, because that is the text zone**; gear at the extreme left/right
  edges; one bright horizontal band low; silhouettes only; no text anywhere in the image.
- **THE TILE TEST — render it at 200 / 130 / 96px wide and read it.** Three posters failed this in one
  week and **all three failed on TONAL SEPARATION, not design**: Grateful Dead (tie-dye fill on a busy
  scene), New Pop (flat white on a dot grid), Y2K Pop (blue-grey chrome on purple lighting). A poster
  that is beautiful at full size and mud at 96px is a failed poster.
- **Zoom on the real file before describing it.** Three separate wrong calls this month came from
  reading a crop montage at a glance — two alcohol findings (see above) and "the new New Pop board is
  cleaner solid type," which was backwards: the OLD board was solid vinyl letters, the new one builds
  every letter from individual bulbs. Rose: "lets its dotted in like on a LED board."

### DECK JSON — serialization and the data contract

- **Round-trip the serializer or the diff is unreadable.** Verified byte-identical:
  `music-decks.json` → `json.dumps(d, indent=1, ensure_ascii=False)`;
  `family-decks.json` → `separators=(',',':'), ensure_ascii=False`.
  All deck files: literal UTF-8 (no `\u` escapes), no trailing newline. `indent=1` alone is NOT the
  same as the pair above — it moved music-decks.json by 1,790 bytes.
- **Curly apostrophes are load-bearing.** `Livin’ on a Prayer`, `Choosin’ Texas`, `I Keep Forgettin’`.
  A straight apostrophe is a different string and will not match the deck.
- `DECKFILE` (the cache-busting version map) exists in **BOTH index.html and play.html** — bump both
  or the two disagree. play.html also carries its own `SFSBUILD`, currently out of sync at v458;
  pre-existing, harmless, worth fixing when play.html is next touched.
- Film/family/sports decks are plain string arrays; artist decks carry `stdAlbums`, which is the test
  `diffCuts()` uses to pick its tier maths. Keep `HASTIERS` and that test in step.

### HOW A TIER IS ACTUALLY STORED (there is no tier field)

- **THIRDS IS NOT THE MODEL. IT IS THE FAILURE MODE.** Rose, Dec 18 2026: *"we are not doing thirds.
  please put this in the main notes b/c you keep on coming back to this and it is the wrong approach."*
  Every deck is graded CARD BY CARD, category by category, by hand — Know the Game was re-tiered that
  way over two days. The grading is the product. `diffCuts()` falls back to cutting the array in three
  equal parts only when a deck has no `cuts` key, and that fallback exists so nothing crashes, not
  because a third of a deck is Easy. Measured: thirds put 1,721 of 7,363 family cards in the wrong
  tier, 23%, and 68% in 1st Grade.
  **So: never propose thirds, never describe a deck as "cut by thirds" as though that were a setting
  somebody chose, and never report "N vaults are still on thirds" as a finding on its own.** The only
  useful form of that sentence is "this deck is graded and still needs its `cuts` key written."
  This follows directly from the NO PERCENTAGES rule in CARD GRADING above — there is no target split,
  so there is no arithmetic that can produce one.

- A tier is a RANGE OF POSITIONS in the `standard` array. `play.html cardDiff()` reads the card's INDEX.
  The only way to set a tier is to ORDER THE ARRAY: every Easy card, then every Medium, then every Hard.
- The whole `deluxe` array is the EXPERT rung, switched on by `HASDLX` whenever deluxe is non-empty.
  A card tiered Medium but sitting in deluxe will still only ever deal as Expert.
- **A graded deck is not finished until it carries `"cuts":[c,b]`.** The key shipped Dec 15 2026 and
  puts the boundaries where the grader put them. It is guarded, so a bad or stale pair falls back.
  **As of Dec 18 2026 not one deck in the catalogue has the key yet**, which means every hand-graded
  vault is currently being dealt by the fallback. Writing those keys is outstanding work, not a
  design choice. Know the Game is first: 306 Easy / 263 Medium / 166 Hard gives `"cuts":[306,569]`,
  against thirds at 245/490 — about 140 cards dealt at the wrong difficulty without it.
- `HASTIERS` means "this deck's standard array is ORDERED BY DIFFICULTY." Putting an alphabetical vault
  in it deals the first third of the alphabet as Easy. 28 live vaults are currently in HASTIERS with
  alphabetical arrays — that is a real bug, not a grading problem.

### PROCESS — two failure modes to watch for

- **Re-stage before claiming anything about the code.** Staged copies go stale. A claim about `sw.js`
  and a claim about the deck data model were both made this session from snapshots that had moved on.
- **The default pull is toward symmetry.** Thirds, balanced categories, "cut ten and add six." Whenever
  a tidy number appears in a recommendation, that is the tell — check it against the rules above.
- **CLASSIFY FROM THE FILE, NOT FROM THE CATEGORY NAME.** Every wrong call this month shares one
  shape: the genre or the label implied an answer, and the answer was then defended with reasoning
  invented afterwards. Yacht rock → whisky. Honky tonk → back bar. Rock Legends → folk is spent.
  Open the file. Count the thing. Then say it.
- **Verification habits that actually caught bugs.** Chromium + Playwright are preinstalled; serve a
  copy of the repo with `python3 -m http.server` and drive `openVault(id)` directly. Two gotchas:
  the **Quick Start overlay covers the whole page** and must be dismissed (click Skip) before any
  screenshot is meaningful, and the sheet needs **~4000ms** to settle (`in flipped fanpop shuffled`) —
  2600ms catches it mid-animation. **Google Fonts is blocked by the egress proxy (403)**, so renders
  use fallback type; geometry is still valid, typography is not. Background servers do not survive
  between tool calls — relaunch with `nohup` each time.
- **Re-stage before comparing.** A stale staged copy of `art-newpop.jpg` showed the OLD poster and
  nearly produced a wrong verdict on a file Rose had already replaced.

### RECORD tile MASTER TEMPLATE (APPROVED July 19 2026) — Logos/Icons/Record/template/
- **DO NOT recreate record tiles with Gemini/image gen.** Fully scripted:
  `template/make_record_tile.py` (Python 3 + Pillow + numpy; playfair.ttf next to it).
  `python3 make_record_tile.py "<cut/tile-{color}.png>" "<cut/record-{color}.png>" "Artist Name" "<out.png>"`
  — BOTH inputs must be the SAME color; output 512x512 (the app tile size).
- Works by EDITING the existing approved tiles: erases only the artist zone (blends clean
  pixels from the blank record-{color} render — verified tile == straight 512 downscale),
  re-typesets in Playfair 700 with ink auto-sampled from that tile's original text. The
  SUPERFAN SHUFFLE / VINYL LP block, curved rim text + symbols stay byte-identical.
- Line metrics measured off the masters: 1 line y188 (Nirvana) · 2 lines y160/215 (Taylor)
  · 3 lines y145/187/230 (RHCP = the master, longest name). Read
  `template/README-RECORD-TEMPLATE.md` first.
- Approved proofs in `template/proofs/` (rec_proof2_approved.png = sign-off:
  original bronze · regenerated RHCP · new Led Zeppelin teal · new Queen gold).

### STREAM tile v2 (APPROVED July 18 2026) — Logos/Icons/Stream Player/stream-tile-v2-approved.html
- Replaces the ghost-name art with a 2-over-1 THREE-CARD CLUSTER (signals "card game"):
  SONG top-left IN FRONT (full short song title) · LORE tucked top-right BEHIND it — its
  label sits in its own top-RIGHT corner, its answer = artist/lead-singer LAST NAME placed
  to start exactly where the SONG card ends (first name reads as hidden underneath) ·
  ALBUM bottom-front = the artist's MOST RECOGNIZABLE album (never self-titled dup),
  cropped by the art-zone edge a few px BELOW its answer — chrome starts immediately after.
- Tile is now 150x198 portrait; art zone 120px; "Greatest Hits" caption REMOVED; no rank
  number inside the tile (rank number lives only in the label below the icon).
- Cards match the in-game look (white border, diagonal hatch, purple gradient); card glow +
  art-zone wash use the vault --tint; type labels keep FIXED mode colors (Song=cyan,
  Lore=magenta, Album=gold). Layout/rotations are constant — only content + color per artist.
- NOTE: .gcard uses box-sizing:border-box (the rest of the file is content-box) — the
  tuck offset (padding-left:50px) depends on it. Preview PNG sits next to the html.

### TAPE tile MASTER TEMPLATE (APPROVED July 18 2026) — Logos/Icons/Casesette Tape/template/
- **DO NOT recreate tape tiles with Gemini/image gen.** Fully scripted:
  `template/make_tape_tile.py` (Python 3 + Pillow + numpy; bebas.ttf + caveat.ttf next to it).
  `python3 make_tape_tile.py "<Clear Square Cassette2.png>" "Artist Name" "<out.png>" --hex 36B0AC`
- Source = ONE neutral render: `Casesette Tape/Clear Square Cassette2.png` — the script
  colorizes the clear plastic to ANY rank hex (white label + dark reels protected), so the
  10 old colored cassette renders are NOT needed for this template.
- Approved look: top insert strip = dynamic band name (Bebas, rank-tinted paper, the
  CD-disc-face equivalent) · white label = static Caveat script "Mix-Tape" above the reel
  window + smaller "SuperFan Shuffle" below it · reels stay visible (era-tag, no text) ·
  shell tints to rank color. Read `template/README-TAPE-TEMPLATE.md` first (rules + knobs).
- Approved proofs in `template/proofs/` (tape_proof_v3c_approved.png = sign-off). Proof
  artists were TESTS; per-rank artists TBD. The earlier "J-card + loose tape strip" concept
  and the "SFS CD Test"-era experiments are RETIRED — this Clear Square concept replaces them.

### CD tile MASTER TEMPLATE (APPROVED July 18 2026) — Logos/Icons/CD SFS/template/
- **DO NOT recreate CD tiles with Gemini/image gen.** The approved look is fully scripted:
  `template/make_cd_tile.py` (Python 3 + Pillow + numpy; `playfair.ttf` sits next to it).
  One command per tile, pixel-repeatable:
  `python3 make_cd_tile.py "<1. CD Gold.png>" "Artist Name" "<out.png>" --size 1024`
- Read `template/README-CD-TEMPLATE.md` FIRST — it documents the approved rules (full-case crop,
  auto word-split with ONE shared font size, bottom text clear of the hub, GREATEST HITS on the
  spine, tray paper + background auto-tinted lighter shades of each disc color) and the tuning knobs.
- Approved proofs in `template/proofs/` (proof_sheet4_approved.png = the sign-off).
  Proof artists (DMB/Pearl Jam/Radiohead/RHCP) were TESTS — final per-rank artists TBD.
- All 10 source renders share identical geometry (constants in the script header) — if a new
  source render is ever generated, re-verify before trusting output.

------------------------------------------------------------
## Native app path — Capacitor (cross-platform iOS + Android)  [SCAFFOLDED · branch: native-app]
------------------------------------------------------------
- WHY: the iPhone web PWA can't hide the status bar, has no real haptics, and relies on the fragile CSS fake-rotation.
  A Capacitor native shell around the SAME web game fixes all of it — true fullscreen, REAL OS landscape lock (deletes
  the #stage hack), real haptics, reliable keep-awake, remembered permissions. ONE codebase → both iOS and Android.
- Lives on branch **`native-app`** (main / live web PWA untouched). Files added there:
  package.json + capacitor.config.json (appId **com.hutchdesign.superfanshuffle**, webDir=www);
  native.js (feature-detected bridge: SFS.native + lockLandscape / hideStatusBar / keepAwake / haptic — all no-ops on
  the web); scripts/build-web.js (copies web assets into www/); README-NATIVE.md (the Mac/Xcode runbook). play.html +
  index.html load native.js and take the native path only when SFS.native is true; web behavior is unchanged behind guards.
- BUILD (needs a Mac + Xcode + Apple Developer acct $99/yr): `git checkout native-app` → `npm install` →
  `npm run ios:add` → `npm run ios:open` → in Xcode set signing Team, plug in iPhone, press Run. Own phone via cable
  (free Apple ID works but the app expires in 7 days; paid = 1yr + TestFlight). Share via **TestFlight** (up to 10k
  testers, no full review). Android later: `npm install @capacitor/android && npx cap add android` (buildable on Windows, $25 Google one-time).
- App Store gotchas: Guideline 4.2 (must feel like an app, not a bare web wrapper — our native features clear it);
  vault-unlock payments must use Apple In-App Purchase (**15% Small Business Program** / 30% otherwise) — decide the
  payments model before public launch. Add a proper app icon + splash.
- WORKFLOW: keep iterating gameplay / content / look on the WEB (fast loop: push → live ~60s, testable in any browser).
  Only go to Capacitor/Xcode to test native-only things (fullscreen, real rotation, haptics). When the game feels done,
  wrap + TestFlight. The native scaffold is fully guarded, so merging native-app → main is safe (no visible change to the
  live site) and keeps ONE codebase — offered, not yet done.
- **D-U-N-S / Apple org enrollment [Dec 2026].** D&B issued a D-U-N-S for the legal entity **85 Productions, Inc.**
  (confirmation mail Dec 16 2026 to the legal@ address; D&B says Apple can see a new D-U-N-S after 24-48h, so it is
  eligible now). This unblocks enrolling the Apple Developer Program as an ORGANIZATION rather than an individual —
  org enrollment is what puts "85 Productions, Inc." on the App Store listing as seller instead of a personal name,
  and it is what TestFlight + In-App Purchase hang off. Apple matches the business name CHARACTER-FOR-CHARACTER against
  the D&B record, so enter it exactly as D&B wrote it, including the comma and the period after Inc.
  THE NUMBER ITSELF IS NOT RECORDED HERE: this file is committed to a PUBLIC GitHub repo. It lives in the D&B mail
  (subject "Your D&B D-U-N-S Number has been created") and should be kept outside the repo.
- **Banking [decided Dec 19 2026].** Business account going to **Chase Business Complete Banking** - $15/mo
  monthly service fee, waived by a $2,000 MINIMUM DAILY ENDING balance (not an average: one day below breaks it
  for that cycle). Chosen over the $0 fintechs (Mercury, Relay) because they are not banks - deposits sit in
  partner-bank accounts with the fintech keeping the ledger, which is the thing that failed in the 2024 Synapse
  collapse - and because switching banks later would mean re-pointing the Apple payout record (Apple allows only
  ONE bank account) plus every card-on-file. Blocker to watch: the IRS **CP-575** EIN letter. It is never
  reissued; the replacement is a **147C** and can take weeks, so it is the long pole, not the bank.
- Reference doc (local, not in repo): **SuperFanShuffle-Native-Wrapper-Guide.md** in the SFS folder.

------------------------------------------------------------
## Session log — July 17 2026 (CYC: albums complete + homepage mobile + bracket ticket)
------------------------------------------------------------
### SHIPPED (all pushed to main, verified live)
- **Album vote now 49/49.** 111 albums / 1699 tracks from the Master Grid "Add Album Data" tab,
  97.5% with an iTunes preview. preview-urls.json 863/864 (99.9%).
  Rose's rules: Selena merged with The Scene (8 albums); Rihanna 15→9 and JT 9→6 (studio-only,
  matching the existing 32). Blank Type = Studio.
- **Homepage mobile pass**: cards 78% of row (tuned for the PEEK — arrows are desktop-only, so the
  peek is the ONLY scroll signal), 3-line desc, uniform 218px cards, 24px section rhythm, 14px
  head→card, logo un-shrunk, Reddit link now gold+underline.
- **Folk genre renamed** "Folk · Jam · Indie" — 151 occurrences across 52 files. It's the category
  KEY in CYC_ROSTER, not just a header; the picker groups by string equality.
- **Search**: artist-name only, WORD-PREFIX ("em"→Eminem, not Stone Temple Pilots), dots stripped
  ("big"→Notorious B.I.G.). Known gap: "ccr" finds nothing (acronym ≠ prefix) — Rose is building an
  ALIAS TABLE for this.
- **CYC_ROSTER 33→49** on 32 pages. Hip-Hop pool was ZERO — finishing Eminem suggested nothing.
- **Region gradient** unified to Oyster Bay on 48 (11 different colour-sets before). DMB excluded.
- **ON THE LIST chip** green → muted gold (billyjoel only so far).

### OPEN — the bracket-page ticket
1. **Title clamp — BLOCKED, do not retry blind.** `display:-webkit-box` computes to **`flow-root`**
   on `.slot` even when forced INLINE with `!important` (CSS.supports says it's valid). Something
   blockifies it → legacy `-webkit-line-clamp` never engages → `overflow:hidden` just clips harder.
   I shipped this and it was WORSE than the bug (45px box vs the old 77px = more text hidden, no
   ellipsis). Reverted in 581095e.
   **THE TEST IS `scrollHeight <= clientHeight + 2`** on the Miami slot — NOT "are the heights
   uniform". Uniform heights are what CLIPPING looks like; that's exactly how I fooled myself.
   Worst cases: Billy Joel (Miami 2017, Lullabye, Movin' Out), Ariana ("break up with your
   girlfriend, i'm bored").
2. **All Brackets search inside bracket pages** (Rose asked; wants to compare non-BJ options).
   NOTE: chips are hardcoded DOM, not roster-driven — filter the DOM. The homepage filter is scoped
   to `#bracketPickModal`; check the bracket-page modal id before porting.
3. **Region naming**: drop the location, just "Region 1..4". Order = R1 top-left, R2 top-right,
   R3 bottom-left, R4 bottom-right. The regions array is DOM-SLOT indexed [TL, BL, TR, BR] → write
   it 1, 3, 2, 4. 16 brackets currently say "Region 1 (Top Left)".
4. **ALBUM vs BRACKET on homepage cards**: same 15px, ALBUM already `--muted`. But `#7c89a6` is a
   light blue-grey that goes BRIGHT on near-black while gold `#f0a500` is mid-tone — the hierarchy
   is inverted by LUMINANCE, not size. Fix = dim ALBUM (~#5a6478), not shrink it.
5. Biggie 31/32 previews — "Party And Bullshit" is a 1993 Grimey Records film-soundtrack cut, not in
   the US Apple catalog; Spotify licenses it in Kosovo only. Rose: leave blank.
6. Mobile bracket page untouched this session.

### PROCESS NOTES (read these before the next CYC session)
- **I can test mobile**: an iframe gets its OWN viewport, so media queries resolve for real.
  `iframe 412px → contentDocument`. I spent hours saying "can't verify mobile" while reasoning
  through geometry I could have measured.
- **Tiles have a `rise` animation** whose FROM state is `translateY(18px)`. Measure a card before it
  settles and every vertical number is 18px wrong.
- **`.tile-wrap` vs `.tile`**: three separate bugs came from a rule targeting `.tile` losing to one
  targeting the carousel (palette, 10-cap, search). `.tile-more` (All Others) is a DIRECT carousel
  child; `.tile-wrap` is not. Check specificity every time.
- **Never sample one file and report it as the set.** Did it twice today (said "no purple exists"
  after checking only billyjoel — 35 brackets had magenta; said "all 32 brackets are affected" from
  one bracket).
- **iTunes**: `/search` returns EMPTY through the proxy — only `/lookup` works. web_fetch truncates
  at ~70KB MID-STRING; a smaller `limit=` does NOT help (the cap is on the transport and /lookup has
  no pagination) — salvage complete records from the truncated text instead.
- **OneDrive/Excel**: a file open in Excel leaves a `~$` lock and reads as a truncated zip. Also
  seen: the mount pads the file with ~66KB of trailing zeros, pushing the zip's EOCD outside the
  65,557-byte search window → "not a zip file". Fix = find `PK\x05\x06`, truncate there, then open.

------------------------------------------------------------
## Session log — July 5 2026 (iOS fixes + native scaffold)
------------------------------------------------------------
- Pushed to **main**: audio silent-switch unlock + safe-area centering + sw v3 (ca3ab59); screen wake lock (2d6cad6);
  #stage rotation refactor + rotated countdown screens + single motion prompt per session (c9f20ce).
- Pushed to **native-app** branch: full Capacitor scaffold (see section above).
- OPEN / needs device confirm: card centering after the #stage refactor (awaiting a fresh iPhone screenshot); iOS tilt
  direction (DOWN_IS_GOOD +1 guess).
- Reminder: repo is cloud-synced via OneDrive — the bash sandbox sometimes reads half-synced files. Work from a fresh
  /tmp clone and push (the reliable path); the Read tool sees the authoritative OneDrive copy.

### UX preference — IMMERSIVE PREFERENCE (Aug 2026)
- Rose wants **immersive / true full-screen for EVERYTHING** (edge-to-edge behind the status bar). SFS is already configured for this: both index.html + play.html have viewport-fit=cover + apple-mobile-web-app-status-bar-style=black-translucent + mobile-web-app-capable; manifest display:fullscreen (display_override [fullscreen,standalone]). This ONLY manifests in the INSTALLED PWA (Android hides the status bar; iOS floats it translucent). In a browser TAB the browser's own bar always shows — not fixable in code. Full-screen surfaces must fill top:0 with content padded by max(env(safe-area-inset-top),Npx).


------------------------------------------------------------
## Session log — Dec 17–18 2026 (SFS: sample cards, Hip Hop, Film & TV art gate)
------------------------------------------------------------
**v466 → v486. All committed in `C:\Users\rsmit\sfs-repo`; Rose pushed through v485, v486 outstanding
at time of writing (`a232371`).**

- **v466** — vault-sheet fan fit. Group `transform:scale` on `.vkfan` at 420/380/340px. The reported
  symptom was "not centered"; measurement showed it was centred and clipping. 0px off-screen 320–560.
- **v467–v480** — **real sample cards for all 19 party vaults + the five Legends.** Every empty vault
  had been showing placeholders ("Gold" on Pop Gold). Includes: Legends label/name swaps fixed on four
  of five; "Bruce Springsteen and the E Street Band" added as its own card alongside the solo card in
  both rocklegends and musiclegends (Rose: "It can have both cards. The whole game is the honor
  system"); the `cats[]` mechanism and empty-label support added so a vault can state its own axis.
- **v481** new Grateful Dead poster · **v483** New Pop LED lineup board · **v484** Y2K Pop brighter title.
  All three replaced posters that failed the tile test on tonal separation.
- **v482** — **new `hiphop` party vault**, replacing the dangling `oldschoolhiphop` id that had been
  rendering an empty Hip-Hop row. **v485** — its card art + CARDART entry.
- **v486** — **eight Film & TV vaults had card art in the repo and no CARDART entry**, so none of them
  rendered a sample fan. Added the gates plus `FILMSAMP`, naming a real card from each Easy/Medium/Hard
  band: gr_actors (Tom Hanks / Jean Smart / Andre Braugher), gr_movieactors (Marlon Brando / Dustin
  Hoffman / Max von Sydow), gr_tvactors (James Gandolfini / Rhea Seehorn / Norman Reedus), gr_movies
  (Shawshank / Parasite / Mystic River), gr_tv (Breaking Bad / The Good Place / Cheers), tv_drama
  (The Sopranos / Mare of Easttown / Slow Horses), tv_action (Buffy / Firefly / Banshee), tv_crime
  (Columbo / Mindhunter / Southland). All verified in-deck, in band, no repeats.
- **CLAUDE.md** — ALCOHOL section written, then rewritten after both of its findings were overturned.

### Infrastructure proved out this session
- **Google Drive connector works end-to-end.** A file created in `_sfs-outbox` appeared on the PC in
  under 10 seconds. **`disableConversionToGoogleType: true` is MANDATORY** — without it .txt/.html/.json
  become Google Docs and sync down as useless pointers. Note `Crown Your Champion` lives under
  **"My Computer"** (`folderProperties.syncedComputer`), i.e. Drive-for-Desktop folder backup, not My Drive.
- **`PHONE-PUSH.ps1` / `.cmd` built, UNTESTED.** Raw `TcpListener` on :8099 (no admin, no URL ACL),
  12-char token in `.push-token`, mobile page with Push and Commit+Push. Uses `git add -u` so it
  structurally cannot pick up the repo's 63 untracked junk files. All three files are in `.gitignore`
  (`558220a`) so the LAN secret never reaches the public repo. Must run **as Rose, in her logged-in
  session** — Credential Manager is per-user, so Startup shortcut or Task Scheduler "run only when
  logged on", never a service. Needs a Windows Firewall allow for PowerShell on first run.
- **`git add .` is still banned** — 63 untracked junk files in the clone. Always add explicitly.

### OPEN — carried forward
- **Push `a232371` (v486).**
- **Delete permission on `sfs-repo`** — would end the lock-file sweeping. Offered three times.
- **Family Excel** — Rose: "i'm going to give you the final excel to use for family so no need to write
  in now." Until it lands, **all St Patrick's work exists only in chat**: category renames (DRINK→THE
  PUB, OLD COUNTRY→COUNTRYSIDE + GEOGRAPHY, ACTOR+TV+MUSIC+WRITERS→SCREEN), 14 new cards incl. Michael
  Collins / Waterford Crystal / Irish Linen / Irish Tweed / Samhain, Orange cut from SYMBOLS, Green
  River → Chicago River (Green), the deliberate Limerick duplicate (WRITERS + GEOGRAPHY), and the
  missing `"cuts":[60,114]` key — without which thirds mis-tier 28 of 145 cards (19%).
- **The 66-card `fam_sportswords` xlsx** is delivered but not applied to family-decks.json.
- **28 alphabetical vaults are in HASTIERS** — real bug, deals the first third of the alphabet as Easy.
- **`"I Keep Forgettin'"` is sitting in the `bowie` deck.** It is Michael McDonald's song; Bowie never
  recorded it. Flagged, not fixed.
- **Hip Hop Legends poster** now looks dated beside the new Hip Hop one. Hip-Hop row 1 is one tile.
- **Jimi Hendrix naming** — "The Jimi Hendrix Experience" vs "Jimi Hendrix" in the Rock deck, undecided.
- Willis Tower duplicated in `fam_geography`; `fam_stpatrick` still has no `cuts` key.
