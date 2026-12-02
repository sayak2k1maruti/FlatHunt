---
name: flathunt
description: Find, score and track rental flats (Bangalore first) from NoBroker, Housing.com and others using Claude in Chrome. Publishes a report artifact the user can rate, and learns from those ratings. Usage /flathunt [setup|run|learn|report|status]. Default is run.
---

# /flathunt

Work from the project root (the folder holding this repo's `CLAUDE.md`). Follow the hard rules in `CLAUDE.md`.

Subcommands (from `$ARGUMENTS`, default `run`):

## setup
0. If `prefs.yaml` doesn't exist, run `python3 scripts/store.py init` first. It copies `prefs.example.yaml` and creates `data/`. `prefs.yaml` and `data/` are git-ignored because they're personal.
1. Read `prefs.yaml`. Interview the user with AskUserQuestion, at most 4 questions per call, only for fields that are empty or that the user wants changed: commute anchor and max minutes, localities (offer to suggest some), BHK, rent range, furnishing, tenant type, move-in date, must-haves and deal-breakers.
2. If they want suggestions, give 5–8 localities within the commute limit with a one-line reason and typical 2BHK rent for each (use WebSearch), and let them pick.
3. Write `prefs.yaml`, show a short summary, and run `python3 scripts/store.py init` to create the `data/` folders.
4. If `data/state.json` has no `artifact_url`, publish the report (see **report**).

## run
1. **Load** `prefs.yaml`, `data/taste.md` and `data/state.json`. If prefs are empty → run setup first (when interactive) or stop with a message (when headless).
2. **Sync ratings**: do the **learn** steps 1–2 (pull ratings into the store). Regenerate taste only if new ratings arrived since `last_ratings_sync`.
3. **Scout**: for each enabled portal, **one at a time** (they share one browser), launch the `portal-scout` agent with: the portal name, localities (capped by `limits.max_localities_per_run`, rotating through them across runs by least recently searched; record this in state), the filters and limits, and the output path `data/runs/<date>/<portal>.json`. If the Chrome tools aren't available, stop and say Chrome must be running with the extension connected.
4. **Merge**: `python3 scripts/store.py merge data/runs/<date>/` → prints JSON counts {new, changed, seen, gone} and writes `data/runs/<date>/to_score.json` (new + changed + previously unscored, excluding rejected).
5. **Score**: split `to_score.json` into batches of about 10 and run `listing-analyst` agents **in parallel** (up to 4 at once). Each gets: the batch path, `prefs.yaml`, `data/taste.md`, the rubric `.claude/skills/flathunt/scoring.md`, a few calibration examples from `python3 scripts/store.py examples` (top and bottom rated), and an output path `data/runs/<date>/scored_<n>.json`.
6. **Apply scores**: `python3 scripts/store.py apply-scores data/runs/<date>/`.
7. **Publish** (artifact URL in `data/state.json`):
   a. ArtifactData `list` the collection `listings` (`query.limit` 1000, page with `next_cursor`, and pass `out_dir: data/runs/<date>/remote` so the bodies don't fill the context). From the result lines, write `data/runs/<date>/versions.json` = `{doc_id: version}`.
   b. `python3 scripts/store.py export data/runs/<date> data/runs/<date>/versions.json` prints the batch files.
   c. For each `batch_<n>.json`, call ArtifactData `batch` with `writes` = that file's JSON array, unchanged. Its entries already carry `file_path` and `if_version`. If a batch fails on a version conflict, re-list and redo steps a–c once.
   d. Set `runs/<date>`: {date, counts, portals_ok, portals_blocked, top_new: [doc_ids], price_drops: [doc_ids]}. If that doc already exists from a run earlier today, pass its `if_version`.
8. **Summary**: print a table of the top 10 by score (new ones marked), price drops, blocked portals, and the artifact link. If any *new* listing has a score ≥ `notify_score_threshold`, send a PushNotification ("FlatHunt: N strong new flats, top: <title> ₹<rent>").

## learn
1. ArtifactData `list` the collection `ratings` (paginate). Each doc: {uid, stars 1–5|null, status: shortlist|reject|visited|contacted|null, note, updated_at}.
2. Save them to `data/ratings.json` and run `python3 scripts/store.py apply-ratings data/ratings.json`.
3. If there are ≥3 rated listings, rewrite `data/taste.md`: compare the features of liked flats (≥4★ or shortlist) with disliked ones (≤2★ or reject). Look at locality, price per sqft, floor, furnishing, society vs standalone, amenities, listing age, words in notes. Write up to 10 bullet points, each stating a soft preference, its strength (weak/moderate/strong) and evidence (uids or a short quote from a note). Don't overfit to a single example.
4. If notes state an absolute rule ("never ground floor", "must have parking"), *propose* a `prefs.yaml` edit. When interactive, ask before applying. When headless, list it under "Suggested prefs changes" in the summary.
5. Update `last_ratings_sync` in `data/state.json`.

## report
Build or rebuild `report/index.html` (load the `artifact-capabilities` and `artifact-design` skills first). Publish it with the `db` capability and these rules: `listings` and `runs` read `view`, write `owner`; `config` read and write `owner`. Then save its URL in `data/state.json > artifact_url`. When republishing, use the same `file_path`. Data lives in the artifact's DB, not in the HTML.

## status
Print the store's counts by state, the last run date, the number of ratings, the shortlist and the artifact link.

## Listing schema (store + artifact `listings` docs)
```
uid            "<portal>:<portal_id>"
portal, portal_id, url, title
locality, address, lat, lng
bhk (int), sqft (int), rent (int INR/mo), maintenance (int|null), deposit (int|null)
furnishing     unfurnished|semi|full|null
floor, total_floors, facing, age_years, society (str|null)
tenant_pref, available_from, posted_on (YYYY-MM-DD|null), owner_type owner|broker|unknown
amenities [str], photo (url|null), description (str ≤600 chars)
also_on [uid]  duplicates found on other portals
first_seen, last_seen, status new|seen|changed|gone, rent_history [[date, rent]]
score (0-100), why, pros [str], cons [str], questions [str], red_flags [str], commute_min
rating: {stars, status, note}
```
