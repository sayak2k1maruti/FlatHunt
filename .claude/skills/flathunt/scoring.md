# Scoring rubric (0–100)

## 1. Hard filters → score 0, `why` = "Filtered: <reason>"
- Rent above `rent.max` by more than 5%, or BHK not in `bhk`.
- A deal-breaker is clearly present (for example floor=0/"Ground" when "ground floor" is one). For "broker", treat a listing as a broker listing when owner_type=broker **or** the description has explicit broker wording ("brokerage", "brokerage applicable", "commission"). Vaguer hints ("multiple options", "call for more") are only a red flag.
- A must-have is clearly absent (stated as missing, not just not mentioned).
- Tenant preference excludes the user's `tenant_type`.
- Sqft below `min_sqft` by more than 10%.
When the data is unknown, do not filter. Lower the confidence and add a question for the owner instead.

## 2. Weighted score (when not filtered)
| Factor | Weight | How |
|---|---|---|
| Commute | 25 | ≤50% of max_minutes → 25, at max → 10, over max → 0 (linear). Use a cached estimate per locality and anchor (see below). |
| Value | 20 | Rent per sqft compared with the locality median (helper: `store.py median <locality> <bhk>`). 20% cheaper → 20, at median → 12, 20% dearer → 4 (linear, clamped). If the median has n < 5, use 12 (neutral) and set confidence ≤ med. Subtract 3 if deposit > max_deposit_months × rent. |
| Fit to prefs | 20 | Budget 6 (at or below the midpoint of min/max → 6, at max → 2), furnishing in prefs 3, sqft ≥ min_sqft 3, available by move_in_by (or unknown) 2, must-haves 6 × (confirmed present ÷ total; unknown counts half). |
| Taste fit | 15 | How well it matches the soft preferences in `data/taste.md` and looks like the user's highly rated examples rather than the low ones. Neutral (8) when taste.md is empty. |
| Quality | 10 | Gated society, lift, power backup, parking, newer building, nice-to-haves, good photos and a clear description. |
| Freshness / trust | 10 | Posted ≤7 days → 8, ≤30 → 5, older or unknown → 2. Add 2 for a confirmed owner listing. |

## 3. Red flags (list them in `red_flags`, −5 each, max −15)
- Rent more than 30% below the locality median (possible bait listing).
- Listed as "owner" but the description hints at a broker ("multiple options", "call for more"). Explicit brokerage wording is a hard filter instead (see §1).
- No photos or obvious stock photos, or the same photos on a listing with a different address.
- Posted more than 60 days ago and still "available immediately".
- Deposit of 10 months or more.

## 4. Commute estimate
Keep a cache in `data/commute_cache.json` keyed by `"<locality>|<anchor>|<mode>"`. On a miss, WebSearch "<locality> to <anchor> travel time peak hours" and take a sensible peak-hour figure (Bangalore traffic: be conservative). Store `{minutes, source, date}`. Refresh after 30 days. If no peak-hour figure turns up, use the fallback: road km × 4 + 10 minutes for car/bike (Bangalore peak), with `source: "fallback km*4+10"`. Take km from the search results, or estimate it from a map if you have to. Never leave commute empty.

## 5. Output per listing
`{uid, score, why (≤2 sentences, concrete), pros [≤4], cons [≤4], questions [≤4 things to ask the owner], red_flags [], commute_min, confidence: low|med|high}`
