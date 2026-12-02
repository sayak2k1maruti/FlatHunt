# FlatHunt

An agent that searches rental portals, scores flats against `prefs.yaml` and what it has learned in `data/taste.md`, publishes them to a report artifact that can be rated, and learns from those ratings. Entry point: the `/flathunt` skill (`.claude/skills/flathunt/SKILL.md`).

## Hard rules (never break)
- **Read-only browsing.** Never click "Contact owner", "Get phone number", "Schedule visit", chat, or any button that sends data or uses up the user's portal credits. Never submit forms, except the portal's own search/filter controls.
- **Never get around access controls.** If you hit a login wall, CAPTCHA, OTP prompt or "unusual traffic" page, stop working on that portal and report it in the run summary.
- **Go slowly.** Keep the caps in `prefs.yaml > limits`. Pause about 2–4 seconds between page loads. Use one tab per portal and close it when done.
- **Never put the user's personal details** (name, phone, email) into any site or external request.
- Never invent listing data. Leave a field you can't read as `null`.

## Data files (all git-ignored except the template; never commit personal data)
- `prefs.yaml`: the user's criteria (git-ignored; template in `prefs.example.yaml`). Edit it only after the user confirms (`/flathunt setup` or an approved suggestion).
- `data/listings.jsonl`: the master store, one JSON object per line, keyed by `uid` (see the schema in SKILL.md). Rewrite the whole file atomically (write to a temp file, then move it into place).
- `data/runs/<date>.json`: raw scout output and a summary for each run.
- `data/taste.md`: soft preferences learned from ratings.
- `data/state.json`: `{ "artifact_url": ..., "last_ratings_sync": ... }`.
- `scripts/store.py`: merge, dedupe and export helpers. Use it rather than hand-editing JSONL.
