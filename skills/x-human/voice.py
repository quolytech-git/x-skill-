#!/usr/bin/env python3
"""
voice.py - learn how the user actually writes, then check a draft against it.

detect.py answers "does this sound like a person?". This answers "does this
sound like THIS person?". It measures habits that are easy to count and hard
to fake: how long the posts run, whether they start in lowercase, whether
they end with a full stop, how many emoji, how often they ask a question,
contractions, first person, line breaks. Then it shows where a draft breaks
those habits, in plain words.

Build the profile once from 15-50 of the user's own posts (more is better),
and rebuild it every month or so.

Usage
  python3 voice.py build posts.txt                 # posts separated by ---
  python3 voice.py build --csv analytics.csv       # X analytics export
  python3 voice.py show                            # what it learned
  python3 voice.py match draft.txt                 # score a draft or thread
  python3 voice.py match draft.txt --json

The profile is written to ~/.claude/x/voice_profile.json, or to the folder in
the X_AGENT_HOME environment variable, or wherever -o / --profile points.
Everything runs locally. Nothing is uploaded.
"""

import argparse
import csv
import datetime
import json
import os
import re
import statistics
import sys
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))

# Use X's weighted length when xcount.py is next door; plain length if not.
try:
    sys.path.insert(0, os.path.join(HERE, "..", "x-post"))
    from xcount import count as _xcount  # noqa: E402

    def x_length(text):
        return _xcount(text)["weighted"]
except Exception:  # pragma: no cover - only when x-post was not installed
    def x_length(text):
        return len(text)
finally:
    sys.path.pop(0)

MIN_POSTS = 5
GOOD_POSTS = 15
MIN_WORDS_FOR_RATES = 12

SPLIT_RE = re.compile(r"(?m)^[ \t]*---[ \t]*$")
URL_RE = re.compile(r"https?://\S+|www\.\S+")
HANDLE_RE = re.compile(r"(?<![\w@])@\w{1,15}")
HASHTAG_RE = re.compile(r"(?<![\w#])#\w+")
WORD_RE = re.compile(r"[A-Za-z']+")
# A full stop between digits ("$2.2B", "3.5x") is a decimal point, not the end
# of a sentence.
SENT_RE = re.compile(r"(?:[^.!?\n]|(?<=\d)\.(?=\d))+[.!?]*")
CONTRACTION_RE = re.compile(r"\b\w+'(?:s|t|re|ve|ll|d|m)\b", re.IGNORECASE)
FIRST_PERSON_RE = re.compile(r"\b(?:i|i'm|i've|i'd|i'll|me|my|mine)\b", re.IGNORECASE)
NUMBER_RE = re.compile(r"\d[\d,.]*")
EMOJI_RE = re.compile("[\U0001F000-\U0001FAFF☀-➿⬀-⯿]")
QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})

STOPWORDS = set("""a about after all also am an and any are as at be because been but by can
could did do does don't for from get got had has have he her here him his how i i'm if in
into is it it's its just like me more most my no not now of on one or our out over people
so some than that that's the their them then there they this to too up us very was we what
when which who why will with would you your you're""".split())

# name: (kind, label). kind is "binary" (a habit you have or not) or "range".
FEATURES = {
    "length":         ("range", "length (X characters)"),
    "lines":          ("range", "lines"),
    "sentence_words": ("range", "words per sentence"),
    "lower_start":    ("binary", "starts in lowercase"),
    "all_lower":      ("binary", "written all in lowercase"),
    "ends_punct":     ("binary", "ends with . ! or ?"),
    "question":       ("binary", "asks a question"),
    "exclaim":        ("range", "exclamation marks"),
    "emoji":          ("range", "emoji"),
    "hashtags":       ("range", "hashtags"),
    "numbers":        ("range", "numbers"),
    "em_dash":        ("range", "em dashes"),
    "contractions":   ("range", "contractions per 100 words"),
    "first_person":   ("range", "I/me/my per 100 words"),
}
# A range has at least this much room, so a tight profile does not punish noise.
MIN_SPREAD = {"length": 40, "lines": 2, "sentence_words": 4, "exclaim": 1, "emoji": 1,
              "hashtags": 1, "numbers": 1, "em_dash": 1, "contractions": 3,
              "first_person": 3}


def home():
    return os.environ.get("X_AGENT_HOME") or os.path.join(os.path.expanduser("~"), ".claude", "x")


def default_profile_path():
    return os.path.join(home(), "voice_profile.json")


def split_posts(raw):
    return [p.strip() for p in SPLIT_RE.split(raw) if p.strip()]


def features(text):
    """Measure one post. Rate features are None when the post is too short."""
    text = text.translate(QUOTES).strip()
    prose = HASHTAG_RE.sub(" ", HANDLE_RE.sub(" ", URL_RE.sub(" ", text)))
    letters = [c for c in prose if c.isalpha()]
    words = WORD_RE.findall(prose)
    sents = [s for s in SENT_RE.findall(prose) if len(s.split()) >= 2]
    tail = re.sub(r"[\s\U0001F000-\U0001FAFF☀-➿\"')\]]+$", "", prose)
    per100 = 100 / len(words) if len(words) >= MIN_WORDS_FOR_RATES else None
    return {
        "length": x_length(text),
        "lines": len([ln for ln in text.splitlines() if ln.strip()]),
        "sentence_words": (statistics.mean(len(s.split()) for s in sents) if sents else None),
        "lower_start": (1 if letters and letters[0].islower() else 0) if letters else None,
        "all_lower": (0 if any(c.isupper() for c in letters) else 1) if len(letters) >= 10 else None,
        "ends_punct": (1 if tail.endswith((".", "!", "?")) else 0) if tail else None,
        "question": 1 if "?" in prose else 0,
        "exclaim": prose.count("!"),
        "emoji": len(EMOJI_RE.findall(text)),
        "hashtags": len(HASHTAG_RE.findall(text)),
        "numbers": len(NUMBER_RE.findall(prose)),
        "em_dash": text.count("—"),
        "contractions": len(CONTRACTION_RE.findall(prose)) * per100 if per100 else None,
        "first_person": len(FIRST_PERSON_RE.findall(prose)) * per100 if per100 else None,
    }


def _pct(values, q):
    values = sorted(values)
    if len(values) == 1:
        return values[0]
    pos = (len(values) - 1) * q
    lo = int(pos)
    hi = min(lo + 1, len(values) - 1)
    return values[lo] + (values[hi] - values[lo]) * (pos - lo)


def build(posts):
    """Profile from a list of post texts."""
    if len(posts) < MIN_POSTS:
        raise ValueError(f"need at least {MIN_POSTS} posts to learn a voice, got {len(posts)}")
    rows = [features(p) for p in posts]
    profile = {
        "version": 1,
        "built": datetime.date.today().isoformat(),
        "posts": len(posts),
        "features": {},
    }
    for name, (kind, _) in FEATURES.items():
        vals = [r[name] for r in rows if r[name] is not None]
        if len(vals) < MIN_POSTS:
            continue
        if kind == "binary":
            profile["features"][name] = {"kind": kind, "rate": round(sum(vals) / len(vals), 3),
                                         "n": len(vals)}
        else:
            profile["features"][name] = {
                "kind": kind, "n": len(vals),
                "p10": round(_pct(vals, 0.10), 2), "p25": round(_pct(vals, 0.25), 2),
                "median": round(_pct(vals, 0.50), 2), "p75": round(_pct(vals, 0.75), 2),
                "p90": round(_pct(vals, 0.90), 2),
            }
    openers = Counter()
    vocab = Counter()
    for p in posts:
        w = [x.lower() for x in WORD_RE.findall(URL_RE.sub(" ", p.translate(QUOTES)))]
        if w:
            openers[w[0]] += 1
        vocab.update(x for x in w if x not in STOPWORDS and len(x) > 2)
    profile["openers"] = [w for w, n in openers.most_common(10) if n >= 2]
    profile["words"] = [w for w, n in vocab.most_common(25) if n >= 2]
    return profile


def _binary_score(rate, v):
    """Only a strong habit (80%+ one way) is scored. Anything else is a free choice."""
    if v is None or 0.2 < rate < 0.8:
        return None
    habit = 1 if rate >= 0.8 else 0
    return 100.0 if v == habit else round(100 * (1 - abs(rate - v)), 1)


def _range_score(name, f, v):
    if v is None:
        return None
    lo, hi = f["p10"], f["p90"]
    if lo <= v <= hi:
        return 100.0
    spread = max(f["p75"] - f["p25"], MIN_SPREAD.get(name, 1))
    d = (lo - v) if v < lo else (v - hi)
    return round(max(0.0, 100 - 60 * d / spread), 1)


def _advice(name, f, v):
    label = FEATURES[name][1]
    if f["kind"] == "binary":
        r = f["rate"]
        habits = {
            "lower_start": ("You start {p} of posts in lowercase. This one starts with a capital.",
                            "You almost always start with a capital. This one starts lowercase."),
            "all_lower": ("You write {p} of posts all lowercase. This one has capitals.",
                          "You use normal capitals. This one is all lowercase."),
            "ends_punct": ("You end {p} of posts with punctuation. This one trails off.",
                           "You rarely end on a full stop ({p} do). This one does."),
            "question": ("{p} of your posts ask something. This one does not.",
                         "You rarely ask questions ({p} of posts). This one does."),
        }
        a, b = habits[name]
        return (a if r >= 0.8 else b).format(p=f"{r:.0%}")
    def fmt(x):
        return f"{x:.0f}" if abs(x - round(x)) < 0.05 or x >= 10 else f"{x:.1f}"
    return f"{label}: {fmt(v)} here, yours usually run {fmt(f['p10'])}-{fmt(f['p90'])}."


def match_post(text, profile):
    """Score one post against the profile. Returns (score or None, checks)."""
    got = features(text)
    checks = []
    for name, f in profile["features"].items():
        v = got.get(name)
        s = _binary_score(f["rate"], v) if f["kind"] == "binary" else _range_score(name, f, v)
        if s is None:
            continue
        checks.append({"feature": name, "score": s, "value": v,
                       "advice": None if s >= 100 else _advice(name, f, v)})
    if not checks:
        return None, checks
    scores = [c["score"] for c in checks]
    # Same shape as detect.py: one badly broken habit is what people notice.
    overall = statistics.mean(scores) * 0.6 + min(scores) * 0.4
    return round(overall, 1), sorted(checks, key=lambda c: c["score"])


def match(raw, profile):
    """Score a post or a --- separated thread. Returns (score, per-post list)."""
    per_post = []
    for i, post in enumerate(split_posts(raw), 1):
        score, checks = match_post(post, profile)
        per_post.append({"post": i, "score": score, "checks": checks})
    scored = [p["score"] for p in per_post if p["score"] is not None]
    if not scored:
        return None, per_post
    return round(min(statistics.mean(scored), min(scored) + 15), 1), per_post


def load_profile(path=None):
    """Raises FileNotFoundError if missing, ValueError if it is not a profile."""
    path = path or default_profile_path()
    with open(path, encoding="utf-8") as fh:
        try:
            profile = json.load(fh)
        except json.JSONDecodeError as e:
            raise ValueError(f"{path} is not valid JSON ({e.msg}); rebuild it with voice.py build") from None
    if not isinstance(profile, dict) or not isinstance(profile.get("features"), dict) \
            or "posts" not in profile:
        raise ValueError(f"{path} is not a voice profile; rebuild it with voice.py build")
    return profile


TEXT_COLUMNS = ["post text", "tweet text", "text", "post", "tweet", "content", "full_text"]


def posts_from_csv(path, include_replies=False):
    with open(path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        cols = {re.sub(r"[\s_]+", " ", (c or "").strip().lower()): c for c in reader.fieldnames or []}
        col = next((cols[c] for c in TEXT_COLUMNS if c in cols), None)
        if not col:
            raise ValueError(f"no text column found; looked for {', '.join(TEXT_COLUMNS)}")
        out = []
        for row in reader:
            t = (row.get(col) or "").strip()
            if not t or t.startswith("RT @"):
                continue
            if t.startswith("@") and not include_replies:
                continue
            out.append(t)
        return out


def render_profile(p, out=sys.stdout):
    print(f"\nVOICE PROFILE  ·  {p['posts']} posts  ·  built {p['built']}", file=out)
    print("-" * 62, file=out)
    for name, f in p["features"].items():
        label = FEATURES[name][1]
        if f["kind"] == "binary":
            note = "  <- habit" if f["rate"] >= 0.8 or f["rate"] <= 0.2 else ""
            print(f"  {label:<28} {f['rate']:>5.0%} of posts{note}", file=out)
        else:
            print(f"  {label:<28} usually {f['p10']:g}-{f['p90']:g}  (median {f['median']:g})", file=out)
    if p.get("openers"):
        print(f"\n  Opens with:  {', '.join(p['openers'])}", file=out)
    if p.get("words"):
        print(f"  Your words:  {', '.join(p['words'][:15])}", file=out)
    if p["posts"] < GOOD_POSTS:
        print(f"\n  Only {p['posts']} posts. Habits firm up around {GOOD_POSTS}+; add more and rebuild.",
              file=out)
    print("", file=out)


def main():
    ap = argparse.ArgumentParser(description="Learn the user's voice and check drafts against it.")
    sub = ap.add_subparsers(dest="cmd", required=True)
    b = sub.add_parser("build", help="learn a profile from past posts")
    b.add_argument("input", nargs="?", help="posts separated by ---, or - for stdin")
    b.add_argument("--csv", help="X analytics export instead of a text file")
    b.add_argument("--include-replies", action="store_true")
    b.add_argument("-o", "--out", help="where to write the profile")
    s = sub.add_parser("show", help="print what the profile learned")
    s.add_argument("--profile")
    m = sub.add_parser("match", help="score a draft against the profile")
    m.add_argument("input", nargs="?", default="-")
    m.add_argument("--profile")
    m.add_argument("--json", action="store_true")
    args = ap.parse_args()

    def read(p):
        if p == "-":
            return sys.stdin.read()
        with open(p, encoding="utf-8") as fh:
            return fh.read()

    if args.cmd == "build":
        if not args.csv and not args.input:
            ap.error("give a posts file or --csv")
        try:
            posts = (posts_from_csv(args.csv, args.include_replies) if args.csv
                     else split_posts(read(args.input)))
            profile = build(posts)
        except ValueError as e:
            print(f"error: {e}", file=sys.stderr)
            sys.exit(2)
        path = args.out or default_profile_path()
        os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(profile, fh, indent=2)
        render_profile(profile)
        print(f"wrote {path}", file=sys.stderr)
        return

    try:
        profile = load_profile(args.profile)
    except FileNotFoundError:
        print("error: no voice profile yet. Run: voice.py build posts.txt", file=sys.stderr)
        sys.exit(2)
    except ValueError as e:
        print(f"error: {e}", file=sys.stderr)
        sys.exit(2)

    if args.cmd == "show":
        render_profile(profile)
        return

    raw = read(args.input)
    score, per_post = match(raw, profile)
    if args.json:
        print(json.dumps({"voice_match": score, "posts": per_post}, indent=2))
        sys.exit(0 if score is None or score >= 70 else 1)
    print(f"\nVOICE MATCH  ·  profile of {profile['posts']} posts")
    print("=" * 62)
    for p in per_post:
        head = f"  post {p['post']}" if len(per_post) > 1 else "  draft"
        shown = "n/a" if p["score"] is None else f"{p['score']:.1f}"
        print(f"{head:<10} {shown}")
        for c in p["checks"]:
            if c["advice"]:
                print(f"     - {c['advice']}")
    print("-" * 62)
    verdict = "n/a" if score is None else ("MATCH" if score >= 70 else "OFF-VOICE")
    print(f"  {'SCORE':<8} {'n/a' if score is None else f'{score:.1f}'}   {verdict}\n")
    sys.exit(0 if score is None or score >= 70 else 1)


if __name__ == "__main__":
    main()
