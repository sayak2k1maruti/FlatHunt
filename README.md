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

## Requirements

| | |
|---|---|
| [Claude Code](https://docs.claude.com/en/docs/claude-code) | Signed in with a claude.ai account. The report page is a claude.ai artifact. |
| Google Chrome + the [Claude in Chrome](https://claude.com/chrome) extension | The scout browses the portals through it. |
| Python 3.9+ | Only the standard library is used, so there's nothing to `pip install`. |
| macOS | Only needed for the optional daily schedule (launchd). Everything else works wherever Claude Code and Chrome run. |

## Setup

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

## Commands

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
.claude/skills/flathunt/scoring.md   scoring rubric (weights, filters, red flags)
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
| MagicBricks, 99acres, other cities | Not started. See [CONTRIBUTING.md](CONTRIBUTING.md). |

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[MIT](LICENSE)
