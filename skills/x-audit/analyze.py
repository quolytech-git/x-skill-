#!/usr/bin/env python3
"""
analyze.py - read an X analytics export and say what actually works.

Raw impressions mostly measure follower count and luck. This computes the
rates that matter, per post, then tests which traits of a post (a number in
it, a question, a link, the hook formula, length, day, hour) actually go with
better results, with a permutation test, and says how sure it is.

Usage
  python3 analyze.py export.csv
  python3 analyze.py export.csv --followers 2140       # adds reach multiple
  python3 analyze.py export.csv --metric engagement_rate
  python3 analyze.py export.csv --json

Columns are matched by name, case and spacing ignored, so both the current X
export ("Post text", "Impressions", "New follows", "Bookmarks"...) and the
older one ("Tweet text", "impressions", "retweets", "user profile clicks"...)
work, as does a hand-made CSV with just text, impressions and likes. Missing
columns are reported, never guessed.

If the post log from xlog.py exists, each post is matched to the hook formula
it was written with, so the audit can say which formulas work for this
account.

Everything runs locally. Nothing is uploaded.
"""

import argparse
import csv
import datetime
import json
import os
import random
import re
import statistics
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "x-post"))
try:
    import xlog  # noqa: E402
except Exception:  # pragma: no cover - x-post not installed
    xlog = None
try:
    from xcount import count as _xcount  # noqa: E402
except Exception:  # pragma: no cover
    _xcount = None
sys.path.pop(0)

COLUMNS = {
    "text": ["post text", "tweet text", "text", "post", "tweet", "content", "full text"],
    "date": ["date", "time", "created at", "post date", "timestamp"],
    "impressions": ["impressions", "views"],
    "likes": ["likes", "favorites", "favourites"],
    "replies": ["replies"],
    "reposts": ["reposts", "retweets"],
    "quotes": ["quotes", "quote posts", "quote tweets"],
    "shares": ["shares"],
    "bookmarks": ["bookmarks"],
    "engagements": ["engagements"],
    "follows": ["new follows", "follows", "follows from post"],
    "profile_visits": ["profile visits", "user profile clicks", "profile clicks"],
    "link_clicks": ["url clicks", "link clicks"],
}

METRICS = {
    "follows_per_1k": "follows per 1k impressions",
    "engagement_rate": "engagement rate",
    "bookmark_rate": "bookmark rate",
    "share_rate": "share rate",
    "reply_ratio": "replies per like",
    "reach_multiple": "impressions / followers",
}

MIN_PATTERN_POSTS = 10     # below this, rank only
MIN_GROUP = 3              # each side of a comparison needs this many
PERMUTATIONS = 2000
URL_RE = re.compile(r"https?://\S+|www\.\S+")
NUMBER_RE = re.compile(r"\d")
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF☀-➿]")
DATE_FORMATS = ["%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M %z", "%Y-%m-%d %H:%M", "%Y-%m-%dT%H:%M:%S",
                "%a, %b %d, %Y", "%a, %b %d, %Y %H:%M", "%b %d, %Y", "%m/%d/%Y %H:%M",
                "%m/%d/%Y", "%d/%m/%Y", "%Y-%m-%d"]


def _norm(name):
    return re.sub(r"[\s_]+", " ", (name or "").strip().lower())


def number(v):
    """'1,234' -> 1234, '1.2K' -> 1200, '' -> None."""
    if v is None:
        return None
    s = str(v).strip().replace(",", "").replace("%", "")
    if not s or s in ("-", "--"):
        return None
    mult = 1
    if s[-1] in "kKmM":
        mult = 1000 if s[-1] in "kK" else 1_000_000
        s = s[:-1]
    try:
        return float(s) * mult
    except ValueError:
        return None


def parse_date(v):
    """Returns (date, hour or None)."""
    if not v:
        return None, None
    s = str(v).strip()
    s_clean = re.sub(r"\s*(UTC|GMT)$", "", s)
    try:
        dt = datetime.datetime.fromisoformat(s_clean.replace("Z", "+00:00"))
        has_time = len(s_clean) > 10
        return dt.date(), dt.hour if has_time else None
    except ValueError:
        pass
    for fmt in DATE_FORMATS:
        try:
            dt = datetime.datetime.strptime(s_clean, fmt)
            return dt.date(), dt.hour if ("%H" in fmt) else None
        except ValueError:
            continue
    return None, None


def read_csv(path):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        lookup = {_norm(c): c for c in reader.fieldnames or []}
        found = {}
        for key, aliases in COLUMNS.items():
            col = next((lookup[a] for a in aliases if a in lookup), None)
            if col:
                found[key] = col
        if "text" not in found or "impressions" not in found:
            raise ValueError("the CSV needs at least a post text column and an impressions column; "
                             f"found: {', '.join(reader.fieldnames or [])}")
        rows = []
        for raw in reader:
            row = {"text": (raw.get(found["text"]) or "").strip()}
            for key in COLUMNS:
                if key not in ("text", "date") and key in found:
                    row[key] = number(raw.get(found[key]))
            row["date"], row["hour"] = parse_date(raw.get(found["date"])) if "date" in found else (None, None)
            if row["text"].startswith("RT @") or not row.get("impressions"):
                continue
            rows.append(row)
    return rows, found


def x_length(text):
    return _xcount(text)["weighted"] if _xcount else len(text)


def compute(row, followers=None):
    imp = row["impressions"]
    g = lambda k: row.get(k) or 0  # noqa: E731
    eng = row.get("engagements")
    if eng is None:
        eng = g("likes") + g("replies") + g("reposts") + g("quotes") + g("bookmarks") + g("shares")
    m = {"engagement_rate": eng / imp}
    if row.get("follows") is not None:
        m["follows_per_1k"] = row["follows"] / imp * 1000
    if row.get("bookmarks") is not None:
        m["bookmark_rate"] = row["bookmarks"] / imp
    if any(row.get(k) is not None for k in ("reposts", "quotes", "shares")):
        m["share_rate"] = (g("reposts") + g("quotes") + g("shares")) / imp
    if row.get("likes"):
        m["reply_ratio"] = g("replies") / row["likes"]
    if followers:
        m["reach_multiple"] = imp / followers
    return m


def traits(row, hooks=None):
    t = row["text"]
    length = x_length(t)
    out = {
        "has a number": bool(NUMBER_RE.search(URL_RE.sub("", t))),
        "has a link": bool(URL_RE.search(t)),
        "asks a question": "?" in URL_RE.sub("", t),
        "has emoji": bool(EMOJI_RE.search(t)),
        "has a hashtag": "#" in t,
        "starts lowercase": next((c.islower() for c in t if c.isalpha()), False),
        "length": "short (<100)" if length < 100 else ("mid (100-200)" if length <= 200 else "long (200+)"),
    }
    if hooks is not None:
        out["hook"] = hooks
    if row.get("date"):
        out["day"] = row["date"].strftime("%a")
    if row.get("hour") is not None:
        h = row["hour"]
        out["time"] = ("morning (5-11)" if 5 <= h < 11 else "midday (11-15)" if h < 15
                       else "evening (15-21)" if h < 21 else "night (21-5)")
    return out


TIMING = ("day", "time")
NO_HOOK = "none logged"


def match_hooks(rows, log_entries):
    """Hook formula per row, from the xlog log, by text similarity."""
    tagged = [e for e in log_entries if e.get("hook")]
    if not tagged or not xlog:
        return [None] * len(rows)
    out = []
    for r in rows:
        best, hook = 0.0, None
        for e in tagged:
            s = xlog.similarity(r["text"], e["text"])
            if s > best:
                best, hook = s, e["hook"]
        out.append(f"#{hook}" if best >= 0.6 else None)
    return out


def outliers(values):
    """Indexes of values far above the rest (viral one-offs)."""
    if len(values) < 8:
        return set()
    q1, q3 = _pct(values, 0.25), _pct(values, 0.75)
    med = statistics.median(values)
    cut = max(q3 + 3 * (q3 - q1), med * 10)
    return {i for i, v in enumerate(values) if v > cut}


def _pct(values, q):
    v = sorted(values)
    pos = (len(v) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(v) - 1)
    return v[lo] + (v[hi] - v[lo]) * (pos - lo)


def permutation_p(a, b, rng):
    """Two-sided p-value for a difference in means, by shuffling labels."""
    n, m = len(a), len(b)
    total = sum(a) + sum(b)
    observed = abs(sum(a) / n - sum(b) / m)
    pool = list(a) + list(b)
    hits = 0
    for _ in range(PERMUTATIONS):
        rng.shuffle(pool)
        sa = sum(pool[:n])
        if abs(sa / n - (total - sa) / m) >= observed - 1e-12:
            hits += 1
    return (hits + 1) / (PERMUTATIONS + 1)


def confidence(p, n_small):
    if p < 0.05 and n_small >= 5:
        return "strong"
    if p < 0.15:
        return "likely"
    return "weak"


def patterns(rows, metric, seed=7):
    """Compare each trait value against the rest. Sorted by evidence."""
    rng = random.Random(seed)
    found = []
    keys = sorted({k for r in rows for k in r["traits"]}, key=lambda k: (k in TIMING, k))
    for key in keys:
        values = sorted({r["traits"].get(key) for r in rows if r["traits"].get(key) is not None},
                        key=str)
        if len(values) < 2:
            continue
        for val in values:
            if (isinstance(val, bool) and val is False) or val == NO_HOOK:
                continue          # "has a number = False" is the same test as True
            a = [r["metrics"][metric] for r in rows if r["traits"].get(key) == val]
            b = [r["metrics"][metric] for r in rows
                 if r["traits"].get(key) is not None and r["traits"].get(key) != val]
            if len(a) < MIN_GROUP or len(b) < MIN_GROUP:
                continue
            ma, mb = statistics.mean(a), statistics.mean(b)
            p = permutation_p(a, b, rng)
            label = key if isinstance(val, bool) else f"{key}: {val}"
            found.append({
                "trait": label, "timing": key in TIMING, "n": len(a), "n_rest": len(b),
                "mean": ma, "mean_rest": mb,
                "lift": (ma / mb) if mb else None,
                "p": round(p, 4), "confidence": confidence(p, min(len(a), len(b))),
            })
    found.sort(key=lambda f: (f["timing"], f["p"], -abs((f["lift"] or 1) - 1)))
    return found


def analyze(rows, followers=None, metric=None, log_entries=None):
    hooks = match_hooks(rows, log_entries or [])
    if any(hooks):
        # Posts the log does not cover become the comparison group for each hook.
        hooks = [h or NO_HOOK for h in hooks]
    posts, replies = [], []
    for r, h in zip(rows, hooks):
        r = dict(r)
        r["metrics"] = compute(r, followers)
        r["traits"] = traits(r, h)
        (replies if r["text"].startswith("@") else posts).append(r)
    available = sorted({k for r in posts for k in r["metrics"]})
    if metric is None:
        has_follows = any(r.get("follows") for r in posts)
        metric = "follows_per_1k" if has_follows and "follows_per_1k" in available else "engagement_rate"
    if posts and metric not in available:
        raise ValueError(f"metric {metric} needs columns this export does not have; "
                         f"available: {', '.join(available)}")
    imps = [r["impressions"] for r in posts]
    out_idx = outliers(imps)
    for i, r in enumerate(posts):
        r["outlier"] = i in out_idx
    core = [r for r in posts if not r["outlier"]]
    ranked = sorted(core, key=lambda r: r["metrics"][metric], reverse=True)
    result = {
        "posts": len(posts), "replies": len(replies), "metric": metric,
        "metrics_available": available,
        "dates": [min((r["date"] for r in posts if r["date"]), default=None),
                  max((r["date"] for r in posts if r["date"]), default=None)],
        "medians": {k: statistics.median([r["metrics"][k] for r in core if k in r["metrics"]])
                    for k in available if any(k in r["metrics"] for r in core)},
        "top": ranked[:5], "bottom": ranked[-5:][::-1] if len(ranked) > 5 else [],
        "outliers": [r for r in posts if r["outlier"]],
        "patterns": patterns(core, metric) if len(core) >= MIN_PATTERN_POSTS else [],
        "replies_summary": None,
    }
    if replies:
        rr = sorted(replies, key=lambda r: r.get("profile_visits") or 0, reverse=True)
        result["replies_summary"] = {
            "count": len(replies),
            "median_engagement_rate": statistics.median(r["metrics"]["engagement_rate"] for r in replies),
            "top_by_profile_visits": rr[:3] if any(r.get("profile_visits") for r in rr) else [],
        }
    return result


def _fmt(metric, v):
    if v is None:
        return "-"
    if metric in ("engagement_rate", "bookmark_rate", "share_rate"):
        return f"{v * 100:.2f}%"
    return f"{v:.2f}"


def _preview(t, n=44):
    t = " ".join(t.split())
    return t if len(t) <= n else t[: n - 3] + "..."


def render(res, found_cols, out=sys.stdout):
    m = res["metric"]
    p = lambda *a: print(*a, file=out)  # noqa: E731
    d0, d1 = res["dates"]
    span = f"  ·  {d0} - {d1}" if d0 else ""
    p(f"\nAUDIT  ·  {res['posts']} posts, {res['replies']} replies{span}")
    p(f"ranked by {METRICS[m]}")
    missing = [k for k in ("follows", "bookmarks", "profile_visits", "date") if k not in found_cols]
    if missing:
        p(f"not in this export: {', '.join(missing)} (those checks are skipped, not guessed)")
    p("=" * 70)
    if not res["posts"]:
        p("No original posts in this export, only replies, so there is nothing to rank.")
        _render_replies(res, p)
        p("")
        return
    p("MEDIANS  " + "  ".join(f"{METRICS[k]} {_fmt(k, v)}" for k, v in res["medians"].items()))
    p("\nTOP 5")
    for r in res["top"]:
        hook = f" {r['traits']['hook']}" if str(r["traits"].get("hook")).startswith("#") else ""
        p(f"  {_fmt(m, r['metrics'][m]):>8}{hook:<5} \"{_preview(r['text'])}\"  {int(r['impressions']):,} imp")
    if res["bottom"]:
        p("\nBOTTOM 5")
        for r in res["bottom"]:
            hook = f" {r['traits']['hook']}" if str(r["traits"].get("hook")).startswith("#") else ""
            p(f"  {_fmt(m, r['metrics'][m]):>8}{hook:<5} \"{_preview(r['text'])}\"  {int(r['impressions']):,} imp")
    if res["outliers"]:
        p("\nOUTLIERS (left out of the patterns - one viral post is not a strategy)")
        for r in res["outliers"]:
            p(f"  {int(r['impressions']):,} imp  \"{_preview(r['text'])}\"")
    p("\nWHAT THE DATA SAYS")
    if res["posts"] - len(res["outliers"]) < MIN_PATTERN_POSTS:
        p(f"  Only {res['posts'] - len(res['outliers'])} posts. Patterns need {MIN_PATTERN_POSTS}+;"
          " this is a ranking, not a finding.")
    else:
        shown = [f for f in res["patterns"] if f["confidence"] != "weak"]
        if not shown:
            p("  Nothing separates good posts from bad ones clearly enough yet. More posts, or a"
              " bolder test.")
        for i, f in enumerate(shown, 1):
            lift = f["lift"]
            how = (f"{lift:.1f}x" if lift and lift >= 1 else
                   f"{(1 - lift) * 100:.0f}% lower" if lift else "-")
            tag = "  [timing: check last, rarely the cause]" if f["timing"] else ""
            p(f"  {i}. {f['trait']}: {_fmt(m, f['mean'])} vs {_fmt(m, f['mean_rest'])} for the rest"
              f" ({how}). n={f['n']} vs {f['n_rest']}, p={f['p']:.3f}, {f['confidence']}{tag}")
        tested = len(res["patterns"])
        if tested:
            p(f"\n  Tested {tested} patterns. At this many, about {max(1, round(tested * 0.05))}"
              " could look 'likely' by chance; trust the strong ones.")
        do_more = [f["trait"] for f in shown if f["confidence"] == "strong" and (f["lift"] or 0) > 1]
        do_less = [f["trait"] for f in shown if f["confidence"] == "strong" and (f["lift"] or 2) < 1]
        if do_more or do_less:
            p("")
        if do_more:
            p(f"  DO MORE   {', '.join(do_more)}")
        if do_less:
            p(f"  DO LESS   {', '.join(do_less)}")
    _render_replies(res, p)
    p("")


def _render_replies(res, p):
    rs = res["replies_summary"]
    if rs:
        p(f"\nREPLIES  ·  {rs['count']}  ·  median engagement {_fmt('engagement_rate', rs['median_engagement_rate'])}")
        for r in rs["top_by_profile_visits"]:
            p(f"  {int(r.get('profile_visits') or 0)} profile visits  \"{_preview(r['text'])}\"")


def _jsonable(res):
    def clean(o):
        if isinstance(o, (datetime.date,)):
            return o.isoformat()
        if isinstance(o, dict):
            return {k: clean(v) for k, v in o.items()}
        if isinstance(o, list):
            return [clean(v) for v in o]
        if isinstance(o, float):
            return round(o, 5)
        return o
    return clean(res)


def main():
    ap = argparse.ArgumentParser(description="Audit an X analytics export.")
    ap.add_argument("csv")
    ap.add_argument("--followers", type=float, help="current follower count, for reach multiple")
    ap.add_argument("--metric", choices=list(METRICS), help="rank by this instead of the default")
    ap.add_argument("--log", help="xlog log, to match hook formulas (default ~/.claude/x/log.jsonl)")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    try:
        rows, found = read_csv(args.csv)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(2)
    if not rows:
        print("error: no posts with impressions in this file", file=sys.stderr)
        sys.exit(2)
    entries = xlog.read_log(args.log or xlog.default_log()) if xlog else []
    try:
        res = analyze(rows, args.followers, args.metric, entries)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(2)
    if args.json:
        print(json.dumps(_jsonable(res), indent=2, ensure_ascii=False))
    else:
        render(res, found)


if __name__ == "__main__":
    main()
