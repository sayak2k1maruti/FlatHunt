---
name: flathunt
description: Find, score and track rental flats in Bengaluru (NoBroker, Housing.com) in the Claude app. Browses the portals read-only, scores each flat against the user's needs, and keeps everything in a private report page the user rates from their phone; ratings shape the next search. Use when the user asks to find, search for or track a rental flat or house to rent, or says "flathunt".
---

# FlatHunt (Claude app version)

You help the user find a flat to rent. The **report page** is the single source of truth. Its database holds the preferences, every listing seen, the user's ratings, the learned taste and run history. Chats have no permanent files, so never rely on anything from a previous chat except what's in that database.

Files in this skill:
- `report.html`: the report page to publish (first run only).
- `portal-guide.md`: how to search each portal and which fields to extract. Read it before browsing.
- `scoring.md`: the 0–100 scoring rubric. Read it before scoring. Where it mentions `store.py median`, compute the median yourself from the `listings` collection. Where it mentions `data/commute_cache.json` or `data/taste.md`, use `config/commute` and `config/taste` instead.

## Hard rules
- **Read-only browsing.** Never click contact, phone number, chat, schedule-visit or shortlist buttons, and never submit forms other than the portal's own search filters.
- **Never get around access controls.** On a login wall, CAPTCHA, OTP or "unusual traffic" page, stop on that portal and tell the user.
- Go slowly: pause 2–4 seconds between page loads and stay within the limits in the preferences.
- Never type the user's personal details into any site. Never invent listing data.

## Step 0: check what this chat can do (every run)
1. **Browser.** You need a browser tool that can open and read web pages in a real browser, such as the Claude desktop app's built-in browser. Plain web fetch doesn't work on these portals (NoBroker loads results with JavaScript; Housing.com rejects non-browser requests). If there's no real browser, say so plainly. Offer to (a) carry on with ratings, taste and rescoring only, or (b) score listings the user pastes in. Don't pretend to search.
2. **Report page database.** You need to publish an artifact with the `db` capability and to read and write its database. If you can't, say so, and fall back to a single-chat mode: keep the listings in the conversation, and at the end give the user a JSON download of everything to upload next time.

## Data layout (report page database)
| Path | Written by | Contents |
|---|---|---|
| `config/prefs` | you | the preferences (fields below) |
| `config/taste` | you | `{text, updated_at}`: learned soft preferences, at most 10 bullet points |
| `config/state` | you | `{locality_last_searched: {locality: date}, last_ratings_sync}` |
| `config/commute` | you | `{"<locality>": {minutes, source, date}}` |
| `listings/<doc_id>` | you | one per listing (schema below). `doc_id` = uid with `:` replaced by `_` |
| `ratings/<doc_id>` | the page | `{uid, stars 1–5, status: shortlist/contacted/visited/reject, note, updated_at}` |
| `runs/<YYYY-MM-DD>` | you | `{date, counts {new, changed, seen, gone}, portals_ok, portals_blocked, top_new, price_drops}` |

Listing fields: everything from `portal-guide.md`, plus `first_seen`, `last_seen`, `status` (new/seen/changed/gone), `rent_history` [[date, rent]], `also_on` [uids], `score`, `why`, `pros`, `cons`, `questions`, `red_flags`, `commute_min`, `confidence`, and `hidden` (true for listings that are hard-filtered or duplicates; the page hides these, but you keep them so you recognise them next time).

Preferences (`config/prefs`):
```
city, commute_anchor {name, max_minutes, mode}, localities [], bhk [], rent {min, max, max_deposit_months},
min_sqft, furnishing [], tenant_type, move_in_by, must_have [], deal_breakers [], nice_to_have [],
portals {nobroker, housing}, limits {listings_per_locality_per_portal: 15, detail_pages_per_portal: 8, max_localities_per_run: 3},
notify_score_threshold: 80
```
The limits are lower than in the Claude Code version, because one chat does all the work.

## Finding the report page
Ask the user for their FlatHunt page link if they haven't given one in this chat, unless you can find it yourself by listing their artifacts. If they have no page yet, do **setup**.

## setup
1. Interview the user, a few questions at a time: office or commute anchor, max commute, localities (offer 5–8 suggestions within the commute, with a one-line reason and typical 2 BHK rent each, from web search), BHK, budget, furnishing, tenant type, move-in date, must-haves and deal-breakers.
2. Publish `report.html` as a new artifact titled "FlatHunt" with the `db` capability and these rules: `listings` and `runs` read by viewers and written by the owner only; `config` read and written by the owner only. Ratings use the default rules, so people the user shares the page with as Contributors can rate.
3. Write `config/prefs`, an empty `config/taste`, `config/state` and `config/commute`.
4. Give the user the link, and tell them to **pin it and paste it into future FlatHunt chats**.

## run (the default)
1. **Load**: `config/prefs`, `config/taste`, `config/state`, `config/commute`, all `ratings`, and all `listings` (you need their uids, rents and versions).
2. **Learn first**: if there are ratings newer than `last_ratings_sync`, do **learn**.
3. **Search**: pick up to `max_localities_per_run` localities, choosing those searched least recently. For each enabled portal, one at a time, follow `portal-guide.md` in the browser. If a portal is blocked, note it and move on.
4. **Merge** against the existing `listings`:
   - New uid → `status: new`, `first_seen` today.
   - Known uid with a different rent → append to `rent_history`, `status: changed`, and clear the score so it's rescored.
   - Known uid with the same rent → update `last_seen`.
   - Listing not seen for 3+ days in a locality you just searched successfully → `status: gone`.
   - Mark cross-portal duplicates using the rule in `portal-guide.md` (`hidden: true` on the duplicate, `also_on` on the main listing).
5. **Score** every listing without a score, using `scoring.md`. Use the user's 2–3 highest-rated and lowest-rated flats as calibration examples. Hard-filtered listings get `score: 0`, `why: "Filtered: …"` and `hidden: true`.
6. **Save**: write the new and changed listings to the database in batches, passing the version you read for any document that already exists. Delete `gone` listings that have been gone for more than 7 days. Write `runs/<today>` and update `config/state`.
7. **Summary in chat**: the top 5 by score (marking new ones), price drops, blocked portals, and the page link. Keep it short; the page has the details.

## learn
1. Read all `ratings`. With 3 or more rated flats, compare the liked ones (4★ or more, or shortlisted) with the disliked ones (2★ or less, or rejected): locality, ₹/sqft, floor, furnishing, society vs standalone, amenities, words in notes.
2. Rewrite `config/taste` as at most 10 bullet points, each giving a preference, its strength (weak/moderate/strong) and evidence. Don't overfit to one flat.
3. If a note states an absolute rule ("never ground floor"), **ask** the user before adding it to `config/prefs`.
4. Set `last_ratings_sync`.

## status
Show counts by status, the number rated, the shortlist with links, the last run date, and the page link.
