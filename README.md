# FlatHunt

An AI agent that hunts for rental flats for you. It searches NoBroker and Housing.com in your own Chrome, scores every flat against what you want, and publishes a private report page you can rate from your phone. Your ratings teach the next search what you like.

It runs on [Claude Code](https://claude.com/claude-code), is built for Bengaluru first, and can run every morning on its own.

![FlatHunt report page](docs/images/report-desktop.png)

<p align="center">
  <img src="docs/images/report-mobile.png" width="260" alt="Report page on a phone">
  &nbsp;&nbsp;
  <img src="docs/images/report-dark.png" width="520" alt="Report page in dark mode">
</p>

<sub>The screenshots use fictional sample listings (<code>docs/demo/sample-data.json</code>).</sub>

## What it does

- **Searches** NoBroker and Housing.com through Claude in Chrome, using your normal browser session, so it doesn't need API keys or paid scrapers. It only browses. It never contacts owners or fills in forms, and if it hits a CAPTCHA or login wall it stops and tells you.
- **Deduplicates** across portals, tracks price drops, and notices when a listing disappears.
- **Scores** each flat from 0 to 100. The score covers commute to your office, rent per sqft against the locality median, your must-haves and deal-breakers, your learned taste, and red flags such as a broker posing as an owner or a suspiciously cheap old listing. Each score comes with a two-line reason, pros and cons, and questions to ask the owner.
- **Publishes** a private report page on claude.ai, where you can sort and filter the flats, give them 1–5 stars, mark them Shortlist, Contacted, Visited or Reject, and add notes.
- **Learns** from your ratings by writing what you seem to like to `data/taste.md`, which the next run's scoring uses.
- **Runs daily** at a time you choose, and sends a notification when a strong new match appears.

```mermaid
flowchart LR
    P[prefs.yaml<br/>your criteria] --> S
    S[portal-scout<br/>Claude in Chrome] -->|listings JSON| M[store.py merge<br/>dedupe, price drops, gone]
    M --> A[listing-analyst agents<br/>score 0-100 in parallel]
    T[data/taste.md<br/>learned taste] --> A
    A --> R[Report page<br/>on claude.ai]
    R -->|your stars, status, notes| L[/flathunt learn/]
    L --> T
```

## Two ways to run it

| | **Claude Code** (full version) | **Claude app skill** (no install) |
|---|---|---|
| Who it's for | Comfortable with a terminal | Uses the Claude desktop app |
| Install | Claude Code, Chrome extension, Python | Upload one zip in Settings |
| Browsing | Your Chrome, through Claude in Chrome | The desktop app's built-in browser |
| Runs | On demand **or daily on a schedule** | When you ask in a chat |
| Scoring | Several agents in parallel | One agent, in sequence |
| Where data lives | Local `data/` folder plus the report page | Only the report page's database |
| Status | Store, scoring and page tested | **Not yet tested in the app** ([limitations](#limitations-of-the-claude-app-version)) |

Only want to help someone rate flats? You don't need either one. See [Just rating flats with someone](#just-rating-flats-with-someone).

## Requirements (Claude Code version)

| | |
|---|---|
| [Claude Code](https://docs.claude.com/en/docs/claude-code) | Signed in with a claude.ai account. The report page is a claude.ai artifact. |
| Google Chrome + the [Claude in Chrome](https://claude.com/chrome) extension | The scout browses the portals through it. |
| Python 3.9+ | Only the standard library is used, so there's nothing to `pip install`. |
| macOS | Only needed for the optional daily schedule (launchd). Everything else works wherever Claude Code and Chrome run. |

## Setup (Claude Code version)

**1. Clone the repo**

```bash
git clone git@github.com:sayak2k1maruti/FlatHunt.git
cd FlatHunt
```

**2. Start Claude Code with Chrome turned on**

Make sure Chrome is open and the Claude in Chrome extension is connected, then run:

```bash
claude --chrome
```

**3. Tell it what you're looking for**

```
/flathunt setup
```

It asks a few questions: where you commute to, which localities, BHK, budget, furnishing, must-haves and deal-breakers. It can also suggest localities within your commute. It then:
- copies `prefs.example.yaml` to `prefs.yaml`, which is git-ignored and filled in with your answers;
- creates `data/`, which is also git-ignored;
- publishes your own private report page and saves its link in `data/state.json`.

**4. Run the first search**

```
/flathunt run
```

Watch the first run. The first time it visits each portal, Chrome may ask you to allow the site for Claude. When it finishes, it prints the top matches and the link to your report page.

**5. Rate flats on the report page, then run again**

Every run reads your new ratings before it searches. You can also run `/flathunt learn` on its own to update your taste profile.

**6. Optional: run it every morning (macOS)**

```bash
scripts/install-schedule.sh 09:00      # install or change the time
scripts/install-schedule.sh --uninstall
```

Your Mac needs to be awake with Chrome open at that time. Logs go to `data/logs/`.

## Use it in the Claude app (no Claude Code)

**1. Get the skill zip.** Download [`dist/flathunt-skill.zip`](dist/flathunt-skill.zip) from this repo. If you've changed the skill, rebuild it with `scripts/build-app-skill.sh`.

**2. Upload it.** In the Claude app, go to **Settings → Capabilities → Skills**, choose **Upload skill** and pick the zip. Skills need a paid Claude plan, and on Team or Enterprise plans an admin may need to turn them on.

**3. Use the Claude desktop app.** Searching needs a real browser, and the desktop app has one built in. In Claude on the web, the skill can only rate, learn and rescore; it can't search the portals.

**4. Start a chat:**

> Find me a flat with FlatHunt

The first time, it asks about your commute, localities, budget and must-haves, then creates your private report page. **Pin that page.** Paste its link at the start of later FlatHunt chats so Claude finds your data, unless Claude can find it in your artifacts on its own.

**5. Later chats:** say "Run FlatHunt" (plus your page link) to search again, "FlatHunt learn" after rating, or "FlatHunt status" for your shortlist.

### Limitations of the Claude app version

The app version is built from the same rubric, portal guide and report page as the Claude Code version, but **it hasn't been tested in the Claude app yet.** Known limitations:

1. **Searching needs the Claude desktop app.** NoBroker loads its listings with JavaScript, and Housing.com rejects non-browser requests (HTTP 406), so plain web fetch gets nothing. Claude on the web has no real browser.
2. **Two capabilities are unconfirmed:** whether a skill in the app can (a) drive the desktop app's browser on these sites and (b) read and write the report page's database. The skill checks both at the start of every run and tells you if either is missing. Without the browser, it falls back to scoring listings you paste in. Without the database, it falls back to keeping everything in one chat and handing you a JSON file to bring back next time.
3. **No daily schedule.** It runs only when you ask. The Claude Code version can run every morning.
4. **Smaller, slower runs.** One agent does both searching and scoring in a single chat, so the defaults are lower: about 15 listings per locality per portal and 3 localities per run. Very long runs can still hit the chat's length limit, so run more often rather than bigger.
5. **No files kept between chats.** Your preferences, taste profile, listings and ratings live only in your report page's database. Keep the page link: losing or deleting the page means starting over.
6. **Each person sets it up themselves.** Every friend uploads the zip and gets their own page and data. Updates to the skill need a re-upload.
7. **The same portal risks as the Claude Code version.** CAPTCHAs, login walls and layout changes can block a portal. FlatHunt stops and tells you; it never tries to get around them.
8. **Needs a paid Claude plan**, and an admin may need to allow skills on Team or Enterprise.

## Just rating flats with someone

House-hunting with a flatmate or partner? Only the person running searches needs FlatHunt. Open your report page, click **Share** and add the other person as a **Contributor**. They can rate, shortlist and add notes from their phone with just a claude.ai account, and the next run learns from both of you. Viewers can browse but not rate, and only the owner can change listings or preferences.

## Commands (Claude Code version)

| Command | What it does |
|---|---|
| `/flathunt setup` | Creates or edits your preferences and the report page |
| `/flathunt run` | Syncs ratings, searches, merges, scores, publishes and prints a summary (the default) |
| `/flathunt learn` | Pulls your ratings and rewrites `data/taste.md`. It suggests `prefs.yaml` changes but doesn't apply them without asking you. |
| `/flathunt report` | Rebuilds or republishes the report page |
| `/flathunt status` | Shows counts, your shortlist, the last run and the page link |

## Project layout

```
.claude/skills/flathunt/SKILL.md     orchestrator: the /flathunt command
.claude/skills/flathunt/scoring.md   scoring rubric (shared by both versions)
.claude/skills/flathunt/portal-guide.md  how to search each portal (shared by both versions)
claude-app-skill/flathunt/SKILL.md   Claude app version of the skill
dist/flathunt-skill.zip              ready-to-upload app skill (built by scripts/build-app-skill.sh)
.claude/agents/portal-scout.md       subagent: drives Chrome on one portal
.claude/agents/listing-analyst.md    subagent: scores a batch of listings
CLAUDE.md                            hard rules: read-only browsing, no CAPTCHA bypass, go slowly
scripts/store.py                     local listing store: merge, dedupe, scores, ratings, export
scripts/run-daily.sh                 headless run used by the schedule
scripts/install-schedule.sh          installs the launchd job
report/index.html                    report page (data lives in the page's database, not in the HTML)
prefs.example.yaml                   preferences template
tests/                               unit tests for store.py
docs/demo/                           sample data and screenshot renderer
data/, prefs.yaml                    your personal data (git-ignored)
```

## Privacy and fair use

- Your preferences, listings, ratings and the link to your report page stay in `prefs.yaml` and `data/`, which are both git-ignored.
- The report page is private to your claude.ai account unless you share it.
- FlatHunt is for **personal, low-volume** use. It browses as you would: it caps the number of listings per run, pauses between pages, and never gets around access controls. Follow each portal's terms of use.

## Status

| Part | Status |
|---|---|
| Store, dedupe, price tracking, export | Covered by tests (`python3 -m unittest discover tests`) |
| Scoring agent and rubric | Tested on sample listings |
| Report page and ratings loop | Tested end to end |
| Chrome scout on live NoBroker and Housing.com | **Not yet tested on live sites.** Portal layouts change, and these sites may show CAPTCHAs. Reports and fixes are welcome. |
| Claude app skill | **Built, not yet tested in the app.** See [its limitations](#limitations-of-the-claude-app-version). |
| MagicBricks, 99acres, other cities | Not started. See [CONTRIBUTING.md](CONTRIBUTING.md). |

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
