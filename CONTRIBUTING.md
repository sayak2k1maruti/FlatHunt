# Contributing to FlatHunt

Thanks for helping. This is a small project, so keep pull requests focused.

## Getting set up

Follow the setup steps in the [README](README.md), then check that the tests pass:

```bash
python3 -m unittest discover tests
```

## Where help is most useful

1. **Making the Chrome scout reliable** (`.claude/agents/portal-scout.md`). Run it against NoBroker and Housing.com and report what breaks: URL patterns, filters, fields it reads wrong. Fix the instructions so they hold up.
2. **New portals.** MagicBricks and 99acres are switched off in `prefs.example.yaml`. Add the search entry points and any portal quirks to `portal-scout.md`, then turn them on.
3. **Other cities.** Most of the Bengaluru-specific parts are the `city` field, the portal URL patterns and the commute fallback in `scoring.md`.
4. **Scoring.** If a flat's score looks wrong, open an issue with the listing fields, the score and what you expected, then propose a change to `.claude/skills/flathunt/scoring.md`.
5. **The report page** (`report/index.html`). Possible additions: a map view, a side-by-side comparison of shortlisted flats, export to a sheet.

## Two versions, shared files

The Claude Code version (`.claude/`) and the Claude app version (`claude-app-skill/`) share three files. Edit them in one place only:
- `.claude/skills/flathunt/scoring.md`: the scoring rubric
- `.claude/skills/flathunt/portal-guide.md`: portal entry points, search method and fields
- `report/index.html`: the report page

After changing any of these, or `claude-app-skill/flathunt/SKILL.md`, run `scripts/build-app-skill.sh` and commit the updated `dist/flathunt-skill.zip`.

You can contribute without Claude Code: `store.py`, the tests, the report page and the docs only need Python and Chrome. You can test the app version just by uploading the zip in the Claude desktop app.

## Ground rules

- **Never commit personal data.** `data/` and `prefs.yaml` are git-ignored, so keep them that way. Sample data for tests or docs must be fictional.
- **Browsing stays read-only.** Pull requests that contact owners, use up portal credits, submit forms, or try to get past CAPTCHAs or logins won't be merged. See `CLAUDE.md`.
- **No new Python dependencies** in `scripts/` unless there's a very good reason. It runs on a stock `python3`.
- If you change `store.py`, add or update a test in `tests/test_store.py`.
- If you change `report/index.html`, run `python3 docs/demo/render.py` to regenerate the screenshots in `docs/images/`. This needs Chrome. Check the page in light mode, dark mode and at phone width.

## Testing a change end to end without live portals

1. Put a fake scout file in `data/runs/<today>/nobroker.json`, following the format in `portal-scout.md`.
2. Run `python3 scripts/store.py merge data/runs/<today>`.
3. Ask Claude to score `to_score.json` with the `listing-analyst` agent, then run `python3 scripts/store.py apply-scores data/runs/<today>`.
4. Publish with `/flathunt run` step 7, or just inspect `python3 scripts/store.py export data/runs/<today>`.

## Pull requests

- Use one topic per PR, with a short description of what changed and how you tested it.
- For a scout fix, say which portal and what the page looked like (redact anything personal).
