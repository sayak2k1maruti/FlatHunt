#!/usr/bin/env python3
"""FlatHunt listing store. Uses only the standard library.

Usage:
  store.py init
  store.py merge <run_dir>          merge portal JSONs -> listings.jsonl, write <run_dir>/to_score.json
  store.py apply-scores <run_dir>   apply <run_dir>/scored_*.json
  store.py apply-ratings <file>     apply ratings pulled from the artifact DB
  store.py export <out_dir> [versions.json]  write ArtifactData batch chunks for the report
  store.py examples [n]             top and bottom rated listings, used to calibrate scoring
  store.py median <locality> <bhk>  median rent per sqft and rent for the locality and BHK
  store.py status
"""
import json, os, re, sys, glob, statistics, tempfile
from datetime import date, datetime, timedelta

ROOT = os.environ.get("FLATHUNT_ROOT") or os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
STORE = os.path.join(DATA, "listings.jsonl")
TODAY = date.today().isoformat()
GONE_AFTER_DAYS = 3
SCORE_FIELDS = ("score", "why", "pros", "cons", "questions", "red_flags", "commute_min", "confidence")


def load():
    recs = {}
    if os.path.exists(STORE):
        with open(STORE) as f:
            for line in f:
                line = line.strip()
                if line:
                    r = json.loads(line)
                    recs[r["uid"]] = r
    return recs


def save(recs):
    fd, tmp = tempfile.mkstemp(dir=DATA, suffix=".jsonl")
    with os.fdopen(fd, "w") as f:
        for r in sorted(recs.values(), key=lambda r: r["uid"]):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    os.replace(tmp, STORE)


def norm_loc(s):
    s = (s or "").lower()
    s = re.sub(r"\b(sector|phase|stage|block|layout|nagar|main|road|bangalore|bengaluru)\b", " ", s)
    return re.sub(r"[^a-z0-9]+", " ", s).strip()


def to_int(v):
    if v is None or isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return int(v)
    s = str(v).lower().replace(",", "").replace("₹", "").strip()
    m = re.search(r"([\d.]+)\s*(k|l|lac|lakh|cr)?", s)
    if not m:
        return None
    n = float(m.group(1))
    mult = {"k": 1e3, "l": 1e5, "lac": 1e5, "lakh": 1e5, "cr": 1e7}.get(m.group(2), 1)
    return int(n * mult)


def is_dup(a, b):
    if a["portal"] == b["portal"] or a.get("bhk") != b.get("bhk"):
        return False
    if not (a.get("rent") and b.get("rent") and a.get("sqft") and b.get("sqft")):
        return False
    if norm_loc(a.get("locality")) != norm_loc(b.get("locality")):
        return False
    same_soc = a.get("society") and b.get("society") and norm_loc(a["society"]) == norm_loc(b["society"])
    rent_ok = abs(a["rent"] - b["rent"]) <= 0.03 * a["rent"]
    sqft_ok = abs(a["sqft"] - b["sqft"]) <= 0.05 * a["sqft"]
    return rent_ok and sqft_ok and (same_soc or not (a.get("society") and b.get("society")))


def is_active(r):
    return (r.get("status") != "gone" and not r.get("dup_of")
            and (r.get("rating") or {}).get("status") != "reject")


def cmd_init():
    prefs, example = os.path.join(ROOT, "prefs.yaml"), os.path.join(ROOT, "prefs.example.yaml")
    if not os.path.exists(prefs) and os.path.exists(example):
        import shutil
        shutil.copy(example, prefs)
    for d in ("runs", "logs"):
        os.makedirs(os.path.join(DATA, d), exist_ok=True)
    for name, default in (("taste.md", "# Learned taste\n\n_No ratings yet._\n"),
                          ("state.json", json.dumps({"artifact_url": None, "last_ratings_sync": None,
                                                     "locality_last_searched": {}}, indent=2)),
                          ("commute_cache.json", "{}")):
        p = os.path.join(DATA, name)
        if not os.path.exists(p):
            with open(p, "w") as f:
                f.write(default)
    if not os.path.exists(STORE):
        open(STORE, "w").close()
    print("ok")


def cmd_merge(run_dir):
    recs = load()
    counts = {"new": 0, "changed": 0, "seen": 0, "gone": 0, "dups": 0}
    scraped = set()  # (portal, norm locality) searched successfully
    blocked = []
    for path in sorted(glob.glob(os.path.join(run_dir, "*.json"))):
        base = os.path.basename(path)
        if base.startswith(("to_score", "scored_", "publish", "summary")):
            continue
        try:
            with open(path) as f:
                run = json.load(f)
        except ValueError:
            continue
        if not isinstance(run, dict) or "listings" not in run:
            continue  # not scout output (batch_*, versions.json, ...)
        portal = run.get("portal") or base[:-5]
        if run.get("blocked"):
            blocked.append({"portal": portal, "reason": run.get("reason")})
        else:
            for s in run.get("searches", []):
                scraped.add((portal, norm_loc(s.get("locality"))))
        for l in run.get("listings", []):
            l["portal"] = l.get("portal") or portal
            if not l.get("portal_id"):
                continue
            uid = l.get("uid") or f"{l['portal']}:{l['portal_id']}"
            l["uid"] = uid
            for k in ("rent", "deposit", "maintenance", "sqft", "bhk"):
                if k in l:
                    l[k] = to_int(l[k])
            if uid in recs:
                r = recs[uid]
                old_rent = r.get("rent")
                for k, v in l.items():
                    if v not in (None, "", []):
                        r[k] = v
                r["last_seen"] = TODAY
                if old_rent and r.get("rent") and r["rent"] != old_rent:
                    r.setdefault("rent_history", []).append([TODAY, r["rent"]])
                    r["status"] = "changed"
                    r["score"] = None
                    counts["changed"] += 1
                else:
                    if r.get("status") in ("gone",) or (r.get("status") == "new" and r.get("first_seen") != TODAY):
                        r["status"] = "seen"
                    counts["seen"] += 1
            else:
                l.update(first_seen=TODAY, last_seen=TODAY, status="new",
                         rent_history=[[TODAY, l.get("rent")]] if l.get("rent") else [],
                         score=None, rating=None, also_on=[])
                recs[uid] = l
                counts["new"] += 1

    # gone: searched again without errors, not seen for a while
    cutoff = (date.today() - timedelta(days=GONE_AFTER_DAYS)).isoformat()
    for r in recs.values():
        if r.get("status") != "gone" and (r["portal"], norm_loc(r.get("locality"))) in scraped \
                and r.get("last_seen", TODAY) < cutoff:
            r["status"] = "gone"
            r["gone_since"] = TODAY
            counts["gone"] += 1

    # cross-portal dedupe. The primary is the rated one, then the oldest, then by portal preference.
    prio = {"nobroker": 0, "housing": 1}
    active = sorted((r for r in recs.values() if r.get("status") != "gone"),
                    key=lambda r: (0 if r.get("rating") else 1, r.get("first_seen", ""), prio.get(r["portal"], 9)))
    for i, a in enumerate(active):
        if a.get("dup_of"):
            continue
        for b in active[i + 1:]:
            if not b.get("dup_of") and is_dup(a, b):
                b["dup_of"] = a["uid"]
                if b["uid"] not in a.setdefault("also_on", []):
                    a["also_on"].append(b["uid"])
                counts["dups"] += 1

    save(recs)
    to_score = [r for r in recs.values()
                if is_active(r) and r.get("score") is None]  # a price change clears the score
    with open(os.path.join(run_dir, "to_score.json"), "w") as f:
        json.dump(to_score, f, ensure_ascii=False, indent=1)
    print(json.dumps({**counts, "to_score": len(to_score), "blocked": blocked, "total": len(recs)}))


def cmd_apply_scores(run_dir):
    recs = load()
    n = 0
    for path in glob.glob(os.path.join(run_dir, "scored_*.json")):
        with open(path) as f:
            for s in json.load(f):
                r = recs.get(s.get("uid"))
                if r:
                    for k in SCORE_FIELDS:
                        if k in s:
                            r[k] = s[k]
                    r["scored_at"] = TODAY
                    n += 1
    save(recs)
    print(json.dumps({"applied": n}))


def cmd_apply_ratings(path):
    with open(path) as f:
        raw = json.load(f)
    if isinstance(raw, dict):
        raw = raw.get("documents") or raw.get("docs") or raw.get("items") or list(raw.values())
    recs = load()
    n = 0
    for d in raw:
        doc = d.get("data", d) if isinstance(d, dict) else {}
        uid = doc.get("uid") or d.get("doc_id") or d.get("id")
        if uid in recs:
            recs[uid]["rating"] = {k: doc.get(k) for k in ("stars", "status", "note", "updated_at")}
            n += 1
    save(recs)
    print(json.dumps({"applied": n}))


EXPORT_FIELDS = ("uid", "portal", "url", "title", "locality", "society", "bhk", "sqft", "rent", "maintenance",
                 "deposit", "furnishing", "floor", "total_floors", "owner_type", "available_from", "posted_on",
                 "photo", "amenities", "also_on", "first_seen", "last_seen", "status", "rent_history",
                 "score", "why", "pros", "cons", "questions", "red_flags", "commute_min", "confidence")


def doc_id(uid):
    return re.sub(r"[^A-Za-z0-9_\-.~@+]", "_", uid.replace(":", "_"))[:200]


def cmd_export(out_dir, versions_path=None):
    """Write each doc to <out_dir>/docs/<id>.json and the ArtifactData batch chunks to
    <out_dir>/batch_<n>.json (at most 50 writes each, entries pinned with if_version when the
    doc already exists). versions.json maps doc_id to the version from an ArtifactData list."""
    recs = load()
    versions = {}
    if versions_path and os.path.exists(versions_path):
        with open(versions_path) as f:
            versions = json.load(f)
    docs_dir = os.path.join(out_dir, "docs")
    os.makedirs(docs_dir, exist_ok=True)
    for old in glob.glob(os.path.join(out_dir, "batch_*.json")):
        os.remove(old)
    writes, active_ids = [], set()
    def showable(r):
        # rejected listings stay on the page (Rejected tab) so a rejection can be undone
        return r.get("status") != "gone" and not r.get("dup_of") and not (r.get("score") == 0 and str(r.get("why") or "").startswith("Filtered"))
    for r in sorted(filter(showable, recs.values()), key=lambda r: -(r.get("score") or -1)):
        data = {k: r.get(k) for k in EXPORT_FIELDS}
        data["amenities"] = (data["amenities"] or [])[:12]
        did = doc_id(r["uid"])
        active_ids.add(did)
        p = os.path.abspath(os.path.join(docs_dir, did + ".json"))
        with open(p, "w") as f:
            json.dump(data, f, ensure_ascii=False)
        w = {"op": "set", "collection": "listings", "doc_id": did, "file_path": p}
        if did in versions:
            w["if_version"] = versions[did]
        writes.append(w)
    # remove listings on the page that are no longer active (gone, rejected, duplicates)
    for did, v in versions.items():
        if did not in active_ids:
            writes.append({"op": "delete", "collection": "listings", "doc_id": did, "if_version": v})
    chunks = [writes[i:i + 50] for i in range(0, len(writes), 50)]
    paths = []
    for i, c in enumerate(chunks):
        p = os.path.join(out_dir, f"batch_{i}.json")
        with open(p, "w") as f:
            json.dump(c, f, indent=1)
        paths.append(p)
    print(json.dumps({"sets": len(active_ids), "deletes": len(writes) - len(active_ids), "batches": paths}))


def compact(r):
    return {k: r.get(k) for k in ("uid", "locality", "society", "bhk", "sqft", "rent", "furnishing", "floor",
                                  "owner_type", "amenities", "score", "rating")}


def cmd_examples(n=3):
    rated = [r for r in load().values() if (r.get("rating") or {}).get("stars") or (r.get("rating") or {}).get("status")]

    def val(r):
        rt = r["rating"]
        s = rt.get("stars") or 3
        return s + (1.5 if rt.get("status") == "shortlist" else 0) - (2 if rt.get("status") == "reject" else 0)
    rated.sort(key=val)
    n = int(n)
    print(json.dumps({"liked": [compact(r) for r in rated[::-1][:n] if val(r) >= 4],
                      "disliked": [compact(r) for r in rated[:n] if val(r) <= 2]}, ensure_ascii=False, indent=1))


def cmd_median(locality, bhk):
    key = norm_loc(locality)
    rows = [r for r in load().values() if norm_loc(r.get("locality")) == key and str(r.get("bhk")) == str(bhk)
            and r.get("rent") and r.get("sqft") and not r.get("dup_of")]
    if not rows:
        print(json.dumps({"n": 0}))
        return
    print(json.dumps({"n": len(rows),
                      "median_rent": int(statistics.median(r["rent"] for r in rows)),
                      "median_rent_per_sqft": round(statistics.median(r["rent"] / r["sqft"] for r in rows), 2)}))


def cmd_status():
    recs = load()
    by = {}
    for r in recs.values():
        by[r.get("status")] = by.get(r.get("status"), 0) + 1
    rated = [r for r in recs.values() if r.get("rating")]
    shortlist = [compact(r) for r in rated if r["rating"].get("status") == "shortlist"]
    runs = sorted(os.listdir(os.path.join(DATA, "runs"))) if os.path.isdir(os.path.join(DATA, "runs")) else []
    print(json.dumps({"total": len(recs), "by_status": by, "rated": len(rated),
                      "shortlist": shortlist, "last_run": runs[-1] if runs else None}, ensure_ascii=False, indent=1))


if __name__ == "__main__":
    a = sys.argv[1:]
    if not a:
        sys.exit(__doc__)
    cmds = {"init": cmd_init, "merge": cmd_merge, "apply-scores": cmd_apply_scores,
            "apply-ratings": cmd_apply_ratings, "export": cmd_export, "examples": cmd_examples,
            "median": cmd_median, "status": cmd_status}
    if a[0] not in cmds:
        sys.exit(__doc__)
    cmds[a[0]](*a[1:])
