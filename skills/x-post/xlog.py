#!/usr/bin/env python3
"""
xlog.py - the post log, and the guard that stops the user repeating themselves.

At one or two posts a day, every account starts repeating itself within a
couple of months, and the audience notices before the author does. This
keeps a local log of everything that was approved, and checks each new draft
against it before it is shown.

Commands
  python3 xlog.py add draft.txt --type post --hook 11     # log an approved post
  python3 xlog.py check draft.txt                         # repeat guard
  python3 xlog.py check draft.txt --hook 11               # + hook overuse
  python3 xlog.py recent --days 14                        # what went out lately
  python3 xlog.py import analytics.csv                    # seed from X export

The check reports three things:
  REPEAT       the draft is a near copy of an earlier post        (exit 1)
  SAME IDEA    it covers the same ground in different words       (warning)
  SAME OPENER  it starts with the same words as a recent post     (warning)
  HOOK         the same hook formula was used twice this week     (warning)

The log is ~/.claude/x/log.jsonl (or $X_AGENT_HOME/log.jsonl, or --log), one
JSON object per line. Nothing leaves the machine.
"""

import argparse
import csv
import datetime
import json
import os
import re
import sys

REPEAT = 0.6
SAME_IDEA = 0.35
OPENER_WORDS = 4
OPENER_DAYS = 30
HOOK_DAYS = 7
HOOK_MAX = 2

URL_RE = re.compile(r"https?://\S+|www\.\S+")
TOKEN_RE = re.compile(r"[a-z0-9$%@#']+")
QUOTES = str.maketrans({"‘": "'", "’": "'", "“": '"', "”": '"'})
STOPWORDS = set("""a an and are as at be but by for from had has have i i'm in is it it's its
just me my of on or our so that the their them then there they this to was we were what
when with you your""".split())


def home():
    return os.environ.get("X_AGENT_HOME") or os.path.join(os.path.expanduser("~"), ".claude", "x")


def default_log():
    return os.path.join(home(), "log.jsonl")


def tokens(text):
    text = URL_RE.sub(" ", text.translate(QUOTES).lower())
    text = re.sub(r"(?m)^[ \t]*---[ \t]*$", " ", text)
    return TOKEN_RE.findall(text)


def _shingles(tok, n=3):
    return {tuple(tok[i:i + n]) for i in range(len(tok) - n + 1)}


def similarity(a, b):
    """0-1. The higher of: shared 3-word runs (copying), shared content words (same idea)."""
    ta, tb = tokens(a), tokens(b)
    if not ta or not tb:
        return 0.0
    scores = []
    sa, sb = _shingles(ta), _shingles(tb)
    if sa and sb:
        # Containment, not Jaccard: a sentence lifted into a longer post still counts.
        scores.append(len(sa & sb) / min(len(sa), len(sb)))
    ca = {t for t in ta if t not in STOPWORDS and len(t) > 2}
    cb = {t for t in tb if t not in STOPWORDS and len(t) > 2}
    if ca and cb:
        scores.append(len(ca & cb) / len(ca | cb))
    return round(max(scores), 3) if scores else 0.0


def read_log(path):
    if not os.path.exists(path):
        return []
    out = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if line:
                try:
                    entry = json.loads(line)
                except json.JSONDecodeError:
                    continue      # a hand-edited bad line should not kill the guard
                if isinstance(entry, dict) and isinstance(entry.get("text"), str):
                    out.append(entry)
    return out


def append(path, entry):
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")


def _date(s):
    try:
        return datetime.date.fromisoformat(str(s)[:10])
    except ValueError:
        return None


def check(draft, entries, hook=None, today=None):
    today = today or datetime.date.today()
    findings = []
    scored = sorted(((similarity(draft, e["text"]), e) for e in entries),
                    key=lambda x: x[0], reverse=True)
    for score, e in scored[:3]:
        if score >= REPEAT:
            findings.append({"kind": "REPEAT", "score": score, "entry": e})
        elif score >= SAME_IDEA:
            findings.append({"kind": "SAME IDEA", "score": score, "entry": e})
    opener = tokens(draft)[:OPENER_WORDS]
    if len(opener) == OPENER_WORDS:
        for e in entries:
            d = _date(e.get("date"))
            if d and (today - d).days <= OPENER_DAYS and tokens(e["text"])[:OPENER_WORDS] == opener:
                findings.append({"kind": "SAME OPENER", "score": None, "entry": e})
                break
    if hook is not None:
        recent = [e for e in entries if str(e.get("hook")) == str(hook)
                  and _date(e.get("date")) and (today - _date(e["date"])).days < HOOK_DAYS]
        if len(recent) >= HOOK_MAX:
            findings.append({"kind": "HOOK", "score": None, "entry": recent[-1],
                             "count": len(recent)})
    return findings


def _preview(text, n=70):
    one = " ".join(text.split())
    return one if len(one) <= n else one[: n - 3] + "..."


TEXT_COLUMNS = ["post text", "tweet text", "text", "post", "tweet", "content", "full_text"]
DATE_COLUMNS = ["date", "time", "created at", "post date", "timestamp"]


def import_csv(path, entries):
    have = {" ".join(tokens(e["text"])) for e in entries}
    new = []
    with open(path, encoding="utf-8-sig", newline="") as fh:
        reader = csv.DictReader(fh)
        cols = {re.sub(r"[\s_]+", " ", (c or "").strip().lower()): c for c in reader.fieldnames or []}
        tcol = next((cols[c] for c in TEXT_COLUMNS if c in cols), None)
        dcol = next((cols[c] for c in DATE_COLUMNS if c in cols), None)
        if not tcol:
            raise ValueError(f"no text column; looked for {', '.join(TEXT_COLUMNS)}")
        for row in reader:
            text = (row.get(tcol) or "").strip()
            if not text or text.startswith("RT @"):
                continue
            key = " ".join(tokens(text))
            if key in have:
                continue
            have.add(key)
            d = _date(row.get(dcol)) if dcol else None
            new.append({"date": d.isoformat() if d else None,
                        "type": "reply" if text.startswith("@") else "post",
                        "hook": None, "text": text, "source": "import"})
    return new


def main():
    ap = argparse.ArgumentParser(description="Post log and repeat guard.")
    ap.add_argument("--log", help="log file (default ~/.claude/x/log.jsonl)")
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("add", help="log an approved post")
    a.add_argument("input", help="file, or - for stdin")
    a.add_argument("--type", default="post", choices=["post", "thread", "reply", "quote", "long"])
    a.add_argument("--hook", help="hook formula number from hooks.json")
    a.add_argument("--date", help="YYYY-MM-DD, default today")
    c = sub.add_parser("check", help="check a draft against the log")
    c.add_argument("input", help="file, or - for stdin")
    c.add_argument("--hook")
    c.add_argument("--json", action="store_true")
    r = sub.add_parser("recent", help="what went out lately")
    r.add_argument("--days", type=int, default=14)
    i = sub.add_parser("import", help="seed the log from an X analytics CSV")
    i.add_argument("csv")
    args = ap.parse_args()
    path = args.log or default_log()
    entries = read_log(path)

    def read(p):
        if p == "-":
            return sys.stdin.read()
        with open(p, encoding="utf-8") as fh:
            return fh.read()

    if args.cmd == "add":
        text = read(args.input).strip()
        if not re.sub(r"(?m)^[ \t]*---[ \t]*$", "", text).strip():
            print("error: nothing to log - the draft is empty", file=sys.stderr)
            sys.exit(2)
        posts = len([p for p in re.split(r"(?m)^[ \t]*---[ \t]*$", text) if p.strip()])
        entry = {"date": args.date or datetime.date.today().isoformat(),
                 "type": "thread" if posts > 1 and args.type == "post" else args.type,
                 "hook": args.hook, "posts": posts, "text": text}
        append(path, entry)
        print(f"logged {entry['type']} ({posts} post{'s' if posts > 1 else ''}) to {path}")
        return

    if args.cmd == "import":
        try:
            new = import_csv(args.csv, entries)
        except ValueError as e:
            print(f"error: {e}", file=sys.stderr)
            sys.exit(2)
        for e in new:
            append(path, e)
        print(f"imported {len(new)} posts into {path} ({len(entries)} were already there)")
        return

    if args.cmd == "recent":
        today = datetime.date.today()
        recent = [e for e in entries if _date(e.get("date"))
                  and (today - _date(e["date"])).days <= args.days]
        print(f"\nLAST {args.days} DAYS  ·  {len(recent)} logged")
        print("-" * 62)
        hooks, types = {}, {}
        for e in recent:
            hooks[e.get("hook")] = hooks.get(e.get("hook"), 0) + 1
            types[e["type"]] = types.get(e["type"], 0) + 1
            print(f"  {e['date']}  {e['type']:<6} #{str(e.get('hook') or '-'):<3} {_preview(e['text'], 46)}")
        if recent:
            used = ", ".join(f"#{h} x{n}" for h, n in sorted(hooks.items(), key=lambda x: -x[1]) if h)
            print(f"\n  types: {', '.join(f'{t} {n}' for t, n in types.items())}")
            print(f"  hooks: {used or 'none recorded'}")
        print("")
        return

    draft = read(args.input)
    findings = check(draft, entries, args.hook)
    if args.json:
        print(json.dumps({"checked_against": len(entries), "findings": findings},
                         indent=2, ensure_ascii=False))
    else:
        print(f"\nREPEAT GUARD  ·  checked against {len(entries)} logged posts")
        print("-" * 62)
        if not findings:
            print("  clear. Nothing close in the log.")
        for f in findings:
            e = f["entry"]
            when = e.get("date") or "undated"
            if f["kind"] == "REPEAT":
                print(f"  REPEAT      {f['score']:.0%} like your {when} post. Write a different post.")
            elif f["kind"] == "SAME IDEA":
                print(f"  SAME IDEA   {f['score']:.0%} overlap with {when}. New angle, or skip it.")
            elif f["kind"] == "SAME OPENER":
                print(f"  SAME OPENER same first {OPENER_WORDS} words as {when}. Change the opening.")
            elif f["kind"] == "HOOK":
                print(f"  HOOK        #{e.get('hook')} used {f['count']}x in {HOOK_DAYS} days. Pick another.")
            print(f"              \"{_preview(e['text'])}\"")
        print("")
    sys.exit(1 if any(f["kind"] == "REPEAT" for f in findings) else 0)


if __name__ == "__main__":
    main()
