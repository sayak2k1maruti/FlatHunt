# Portal guide (shared by the Claude Code and Claude app versions)

How to collect rental listings from each portal in a real browser. Read-only: use only search boxes, filters, scrolling, pagination and listing detail pages. Never click contact, phone, chat, shortlist or visit buttons. If you hit a login wall, CAPTCHA, OTP or "unusual traffic" page, stop on that portal and report it as blocked.

## General method
1. Open a new tab. Prefer the portal's own search UI: choose rent, choose the city, type the locality and pick it from the autocomplete, then apply the BHK, rent range and furnishing filters. Sort by newest when that's available.
2. Once you've seen the resulting URL pattern, you may reuse it for the remaining localities by changing just the locality.
3. Scroll and paginate until you reach `limits.listings_per_locality_per_portal` or the end of the results. Pause about 2–4 seconds between page loads.
4. Read listing data from the page text, not screenshots, and don't rely on CSS class names, which change often.
5. Open detail pages for up to `limits.detail_pages_per_portal` of the most promising listings (in budget, right BHK, newest) to fill in description, amenities, deposit, maintenance, floor, facing, building age, society, available_from and posted_on.
6. Close your tab when done.

## Entry points (check them; they change)
| Portal | Entry point | Notes |
|---|---|---|
| NoBroker | `https://www.nobroker.in/property/rent/bangalore/<Locality>` | Results load with JavaScript, so plain HTTP fetches get an empty shell. Filters are URL query params. Listings are owner-posted by default. |
| Housing.com | `https://housing.com/in/rent/flats-for-rent-in-<locality>-bangalore` | Blocks non-browser requests (HTTP 406). BHK and budget are in the URL path or filters. Mixes owner and agent listings. |
| MagicBricks | (not mapped yet) | Contributions welcome |
| 99acres | (not mapped yet) | Contributions welcome |

## Fields to extract (one object per listing)
```
portal, portal_id, uid = "<portal>:<portal_id>", url, title,
locality, address, society, lat, lng,
bhk, sqft, rent, maintenance, deposit,       integers, INR
furnishing: unfurnished|semi|full, floor, total_floors, facing, age_years,
tenant_pref, available_from, posted_on (YYYY-MM-DD),
owner_type: owner|broker|unknown, amenities [str], photo, description (≤600 chars)
```
- `portal_id` is the portal's own property id, taken from the URL or the page.
- Convert money to plain integers: "₹32,000" → 32000, "32K" → 32000, "1.2 L" → 120000. `rent` excludes maintenance when the portal shows them separately.
- `owner_type`: "owner" when the portal says owner or "no brokerage"; "broker" when it says agent, dealer or broker; otherwise "unknown".
- Leave anything you can't read as `null`. Never guess numbers.

## Same flat on two portals
Treat two listings from different portals as the same flat when all of these hold: same BHK, same locality (ignoring case and words like "Layout"/"Sector"), rent within 3%, sqft within 5%, and the society names match or one is missing. Keep the older or rated one as the main listing and list the other's uid in its `also_on`.
