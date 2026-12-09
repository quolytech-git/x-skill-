#!/usr/bin/env python3
"""
xcount.py - count a post the way X counts it, and check a thread post by post.

X does not count characters the way len() does. Its open-source twitter-text
library (config v3) weighs them:

  - Latin, most European scripts, general punctuation: 1
  - Everything else (CJK, most symbols):                2
  - Any emoji, including skin tones and ZWJ families:  2
  - Any URL, whatever its length:                      23 (t.co wraps it)

Text is NFC-normalised first, as X does. The limit is 280 weighted characters
for a standard post. Premium accounts can post up to 25,000, but the timeline
still folds a long post behind "Show more" at about 280, so this script always
shows where that fold lands.

This is a dependency-free reimplementation. Emoji and bare-domain detection
are close to twitter-text, not byte-identical; on an edge case, X's composer
is the judge.

Threads: separate posts with a line containing only ---

Usage
  python3 xcount.py draft.txt
  python3 xcount.py thread.txt
  pbpaste | python3 xcount.py -
  python3 xcount.py draft.txt --premium      # 25,000 limit, fold at 280
  python3 xcount.py draft.txt --json
  python3 xcount.py long.txt --split              # cut into a thread, print it
  python3 xcount.py long.txt --split --number -o thread.txt

--split cuts at paragraph breaks first, then sentences, then words, and only
cuts inside a word when a single word is over the limit. Posts that already
fit are left alone, so it is safe to run on a thread you have half-split by
hand. --number adds "1/N" at the end of each post and reserves room for it.
"""

import argparse
import json
import re
import sys
import unicodedata

LIMIT = 280
PREMIUM_LIMIT = 25000
URL_WEIGHT = 23

# twitter-text v3: code points in these ranges weigh 1, all others weigh 2.
LIGHT_RANGES = [(0, 4351), (8192, 8205), (8208, 8223), (8242, 8247)]

URL_RE = re.compile(
    r"https?://[^\s]+"
    r"|(?<![\w@.])(?:[a-z0-9](?:[a-z0-9-]*[a-z0-9])?\.)+"
    r"(?:com|net|org|io|ai|co|dev|app|xyz|me|so|gg|ly|tv|us|uk|de|fr|ca|au|in|info|biz|link|site|page|sh)"
    r"\b(?:/[^\s]*)?",
    re.IGNORECASE,
)
SPLIT_RE = re.compile(r"(?m)^[ \t]*---[ \t]*$")
HASHTAG_RE = re.compile(r"(?<![\w#])#\w+")


def _is_emoji_base(cp):
    return (0x1F000 <= cp <= 0x1FAFF or 0x2600 <= cp <= 0x27BF
            or 0x2300 <= cp <= 0x23FF or 0x2B00 <= cp <= 0x2BFF
            or cp in (0x203C, 0x2049, 0x2122, 0x2139, 0x3030, 0x303D, 0x3297, 0x3299))


def _is_emoji_modifier(cp):
    return (cp in (0xFE0F, 0xFE0E, 0x20E3) or 0x1F3FB <= cp <= 0x1F3FF
            or 0xE0020 <= cp <= 0xE007F)


def _weight(cp):
    for lo, hi in LIGHT_RANGES:
        if lo <= cp <= hi:
            return 1
    return 2


def weigh_text(text):
    """Weighted length of text with no URLs in it."""
    cps = [ord(c) for c in text]
    total, i, emoji = 0, 0, 0
    while i < len(cps):
        cp = cps[i]
        # Keycap: 1-9 # * then optional FE0F then 20E3 counts as one emoji.
        if (chr(cp) in "0123456789#*" and i + 1 < len(cps)
                and (cps[i + 1] == 0x20E3 or (cps[i + 1] == 0xFE0F and i + 2 < len(cps)
                                               and cps[i + 2] == 0x20E3))):
            i += 3 if cps[i + 1] == 0xFE0F else 2
            total += 2
            emoji += 1
            continue
        # Flag: two regional indicators.
        if 0x1F1E6 <= cp <= 0x1F1FF:
            i += 2 if i + 1 < len(cps) and 0x1F1E6 <= cps[i + 1] <= 0x1F1FF else 1
            total += 2
            emoji += 1
            continue
        if _is_emoji_base(cp):
            i += 1
            # Swallow modifiers and ZWJ-joined parts: one sequence, weight 2.
            while i < len(cps):
                if _is_emoji_modifier(cps[i]):
                    i += 1
                elif cps[i] == 0x200D and i + 1 < len(cps):
                    i += 2
                else:
                    break
            total += 2
            emoji += 1
            continue
        total += _weight(cp)
        i += 1
    return total, emoji


def count(post):
    text = unicodedata.normalize("NFC", post.strip())
    urls = URL_RE.findall(text)
    stripped = URL_RE.sub("", text)
    weight, emoji = weigh_text(stripped)
    return {
        "weighted": weight + URL_WEIGHT * len(urls),
        "urls": len(urls),
        "emoji": emoji,
        "hashtags": len(HASHTAG_RE.findall(text)),
        "text": text,
    }


def fold_at(text, limit=LIMIT):
    """The text that shows before 'Show more' on a long post."""
    out, total = [], 0
    for ch in text:
        w = weigh_text(ch)[0]
        if total + w > limit:
            break
        out.append(ch)
        total += w
    return "".join(out)


SENTENCE_RE = re.compile(r"(?<=[.!?])\s+")
PARA_RE = re.compile(r"\n[ \t]*\n")
NUMBER_RESERVE = len("\n\n99/99")


def weigh(text):
    return count(text)["weighted"]


def _units(text, limit):
    """(piece, how it joins the previous piece) pairs, each under the limit.
    The join is "first" (new paragraph), "line" (new line) or "" (same line)."""
    units = []
    for para in PARA_RE.split(text.strip()):
        para = para.strip()
        if not para:
            continue
        if weigh(para) <= limit:
            units.append((para, "first"))
            continue
        # Too long: keep its own line breaks (a list stays a list), then
        # sentences, then words.
        first = True
        for line in para.split("\n"):
            line = line.strip()
            if not line:
                continue
            sents = [line] if weigh(line) <= limit else SENTENCE_RE.split(line)
            for i, sent in enumerate(sents):
                for j, piece in enumerate(_cut_sentence(sent, limit)):
                    units.append((piece, "first" if first else ("line" if i == 0 and j == 0 else "")))
                    first = False
    return units


# Pieces are only ever joined at whitespace, and no URL, emoji sequence or
# character spans whitespace, so the weight of a join is the sum of its parts.
# Keeping a running total makes splitting linear instead of quadratic.
JOINS = {"first": "\n\n", "line": "\n", "": " "}


def _cut_sentence(sent, limit):
    if weigh(sent) <= limit:
        return [sent]
    out, cur, cur_w = [], "", 0
    for word in sent.split():
        w = weigh(word)
        if cur and cur_w + 1 + w <= limit:
            cur, cur_w = cur + " " + word, cur_w + 1 + w
            continue
        if not cur and w <= limit:
            cur, cur_w = word, w
            continue
        if cur:
            out.append(cur)
        cur, cur_w = word, w
        while cur_w > limit:               # one word longer than a post
            head = fold_at(cur, limit)
            out.append(head)
            cur = cur[len(head):]
            cur_w = weigh(cur)
    if cur:
        out.append(cur)
    return out


def _pack(text, limit):
    posts, cur, cur_w = [], "", 0
    for piece, join in _units(text, limit):
        w = weigh(piece)
        if not cur:
            cur, cur_w = piece, w
            continue
        sep = JOINS[join]
        if cur_w + len(sep) + w <= limit:
            cur, cur_w = cur + sep + piece, cur_w + len(sep) + w
        else:
            posts.append(cur)
            cur, cur_w = piece, w
    if cur:
        posts.append(cur)
    return posts


def split_thread(text, limit=LIMIT, number=False):
    """Split text into posts that each fit `limit`. Existing --- breaks stay."""
    reserve = NUMBER_RESERVE if number else 0
    while True:
        budget = limit - reserve
        posts = []
        for chunk in SPLIT_RE.split(text):
            if not chunk.strip():
                continue
            if weigh(chunk) <= budget:
                posts.append(chunk.strip())
            else:
                posts.extend(_pack(chunk, budget))
        needed = len(f"\n\n{len(posts)}/{len(posts)}") if number else 0
        if needed <= reserve:
            break
        reserve = needed           # 100+ posts: "100/120" needs more room
    if number:
        posts = [f"{p}\n\n{i}/{len(posts)}" for i, p in enumerate(posts, 1)]
    return posts


def main():
    ap = argparse.ArgumentParser(description="Count a post or thread the way X does.")
    ap.add_argument("input", nargs="?", default="-", help="file, or - for stdin")
    ap.add_argument("--premium", action="store_true", help="use the 25,000 long-post limit")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--split", action="store_true", help="cut the text into a thread")
    ap.add_argument("--number", action="store_true", help="with --split, add 1/N to each post")
    ap.add_argument("--limit", type=int, help="override the per-post limit")
    ap.add_argument("-o", "--out", help="with --split, write the thread here")
    args = ap.parse_args()

    if args.input == "-":
        raw = sys.stdin.read()
    else:
        with open(args.input, encoding="utf-8") as fh:
            raw = fh.read()
    limit = args.limit or (PREMIUM_LIMIT if args.premium else LIMIT)

    if args.split:
        thread = "\n---\n".join(split_thread(raw, limit, args.number)) + "\n"
        if args.out:
            with open(args.out, "w", encoding="utf-8") as fh:
                fh.write(thread)
            print(f"wrote {args.out}", file=sys.stderr)
        else:
            sys.stdout.write(thread)
        raw = thread
        # The check below goes to stderr so stdout stays a clean thread.
        sys.stdout.flush()
        sys.stdout = sys.stderr

    posts = [p for p in SPLIT_RE.split(raw) if p.strip()]

    results = []
    for n, post in enumerate(posts, 1):
        c = count(post)
        warnings = []
        if c["weighted"] > limit:
            warnings.append(f"OVER by {c['weighted'] - limit}")
        if c["weighted"] > LIMIT and args.premium:
            warnings.append("folds behind 'Show more' after ~280")
        if n == 1 and c["urls"]:
            warnings.append("link in post 1 - put it in a reply")
        if c["hashtags"] > 1:
            warnings.append(f"{c['hashtags']} hashtags - zero or one on X")
        results.append({"post": n, "weighted": c["weighted"], "limit": limit,
                        "urls": c["urls"], "emoji": c["emoji"],
                        "hashtags": c["hashtags"], "warnings": warnings})

    over = any(r["weighted"] > limit for r in results)

    if args.json:
        print(json.dumps({"posts": results, "ok": not over}, indent=2))
        sys.exit(1 if over else 0)

    kind = "THREAD" if len(results) > 1 else "POST"
    print(f"\n{kind}  ·  {len(results)} post{'s' if len(results) > 1 else ''}  ·  limit {limit:,}")
    print("-" * 62)
    for r in results:
        mark = "OVER" if r["weighted"] > limit else "ok"
        extras = f"{r['urls']} url, {r['emoji']} emoji"
        print(f"  {r['post']:>2}/{len(results):<3} {r['weighted']:>5}/{limit:<6} {mark:<5} {extras}")
        for w in r["warnings"]:
            print(f"         ! {w}")
    first = count(posts[0])["text"] if posts else ""
    if args.premium and count(first)["weighted"] > LIMIT:
        print("\n  Visible before 'Show more':")
        print("  | " + fold_at(first).replace("\n", "\n  | "))
    print("")
    sys.exit(1 if over else 0)


if __name__ == "__main__":
    main()
