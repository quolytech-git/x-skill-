#!/usr/bin/env python3
"""
detect.py - a five-check panel that scores how machine-written a draft looks.

Adapted from linkedin-agent-skill (MIT, Jake Schincariol). Changes for X:
URLs are ignored when counting words, @handles count as concrete markers,
the length floors are lower because X posts are short, and a check that is
too short to judge is left out of the verdict instead of scoring a flat 50.
A single 20-word post is judged on the checks that can see it.

What this is:  five local heuristics modelled on the signals public AI
detectors actually measure - sentence-length variation, concreteness, stock
vocabulary, typographic fingerprint, and voice. Every score is computed on
your machine from the text alone. Nothing is uploaded.

What this is NOT:  GPTZero, Originality, Copyleaks, Winston or Turnitin.
It does not call their APIs and it cannot promise their verdict. It catches
the things they all key on, which is why fixing them tends to move their
numbers too - but the only honest claim is the one on this line.

Each check returns a HUMAN score from 0 to 100. Higher is better.

Usage
  python3 detect.py draft.txt
  pbpaste | python3 detect.py -
  python3 detect.py draft.txt --json
  python3 detect.py before.txt after.txt      # compare two drafts
  python3 detect.py draft.txt --profile p.json # use this voice profile
  python3 detect.py draft.txt --no-profile     # five checks only

VOICE MATCH, the sixth check: if a voice profile exists (built with
voice.py, saved to ~/.claude/x/voice_profile.json), the draft is also scored
against the user's own habits and that score joins the verdict. Without a
profile the panel is the five generic checks.
"""

import argparse
import json
import os
import re
import statistics
import sys
import unicodedata

HERE = os.path.dirname(os.path.abspath(__file__))
LEX = os.path.join(HERE, "slop.json")

sys.path.insert(0, HERE)
import voice  # noqa: E402  (voice.py, next to this file)
sys.path.pop(0)

# A full stop between digits ("$2.2B", "3.5x") is a decimal point, not the end
# of a sentence.
SENT_RE = re.compile(r"(?:[^.!?\n]|(?<=\d)\.(?=\d))+[.!?]*")
WORD_RE = re.compile(r"[A-Za-z']+")
CONTRACTIONS = re.compile(r"\b\w+'(?:s|t|re|ve|ll|d|m)\b", re.IGNORECASE)
PRONOUNS = re.compile(r"\b(i|me|my|mine|we|us|our|you|your)\b", re.IGNORECASE)
NUMBERS = re.compile(r"\b\d[\d,.]*%?\b|\$\d")
PROPER = re.compile(r"(?<![.!?]\s)(?<!^)\b[A-Z][a-z]{2,}\b", re.MULTILINE)
HANDLES = re.compile(r"(?<![\w@])@\w{1,15}")
URL_RE = re.compile(r"https?://\S+|www\.\S+")
QUOTES = str.maketrans({"\u2018": "'", "\u2019": "'", "\u201c": '"', "\u201d": '"'})
MIN_WORDS = 12        # below this, word-rate checks are noise
MIN_SENTENCES = 4     # below this, length variation is noise


def clamp(n):
    return max(0.0, min(100.0, n))


def scale(value, human, machine):
    """Map value onto 0-100 where `human` -> 100 and `machine` -> 0."""
    if human == machine:
        return 50.0
    return clamp((value - machine) / (human - machine) * 100)


def sentences(text):
    # Two-word punches ("Kept 2.") are real variation on X, so they count.
    # Single tokens ("1/", "---") do not.
    return [s.strip() for s in SENT_RE.findall(text) if len(s.split()) >= 2]


def words(text):
    return WORD_RE.findall(text)


def check_burstiness(text):
    """Humans vary sentence length hard. Models write even."""
    lens = [len(s.split()) for s in sentences(text)]
    if len(lens) < MIN_SENTENCES:
        return None, f"n/a - {len(lens)} sentence(s), needs {MIN_SENTENCES}"
    mean = statistics.mean(lens)
    cv = statistics.pstdev(lens) / mean if mean else 0
    score = scale(cv, human=0.70, machine=0.22)
    return score, f"variation {cv:.2f} across {len(lens)} sentences (want 0.55+)"


def check_specificity(text):
    """Numbers, names and concrete nouns. Slop is abstract."""
    w = words(text)
    if len(w) < MIN_WORDS:
        return None, f"n/a - {len(w)} words, needs {MIN_WORDS}"
    per100 = 100 / len(w)
    hits = (len(NUMBERS.findall(text)) + len(set(PROPER.findall(text)))
            + len(set(HANDLES.findall(text))))
    density = hits * per100
    score = scale(density, human=6.0, machine=0.5)
    return score, f"{hits} concrete markers, {density:.1f} per 100 words (want 4+)"


def check_slop(text, lex):
    """Stock vocabulary density against the lexicon."""
    w = words(text)
    if not w:
        return None, "n/a - empty"
    hits, found = 0, []
    for entry in lex["words"] + lex["phrases"]:
        pattern = re.compile(r"\b" + re.escape(entry["find"]).replace(r"\ ", r"\s+") + r"\b",
                             re.IGNORECASE)
        n = len(pattern.findall(text))
        if n:
            hits += n
            found.append(entry["find"])
    density = hits * 100 / len(w)
    score = scale(density, human=0.0, machine=4.0)
    detail = f"{hits} stock terms, {density:.1f} per 100 words"
    if found:
        detail += " (" + ", ".join(sorted(found)[:4]) + (", ..." if len(found) > 4 else "") + ")"
    return score, detail


def check_fingerprint(text):
    """Characters a phone keyboard does not produce."""
    invisible = sum(1 for c in text if unicodedata.category(c) == "Cf")
    em = text.count("—")
    curly = sum(text.count(c) for c in "‘’“”")
    ellip = text.count("…")
    nbsp = sum(text.count(c) for c in "   ")
    total = invisible * 4 + em * 2 + curly + ellip + nbsp
    per1k = total * 1000 / max(len(text), 1)
    score = scale(per1k, human=0.0, machine=12.0)
    detail = (f"{invisible} invisible, {em} em dash, {curly} curly quote, "
              f"{ellip} ellipsis, {nbsp} hard space")
    return score, detail


def check_voice(text, lex):
    """Contractions, person, and the shapes models default to."""
    w = words(text)
    if not w:
        return None, "n/a - empty"
    per100 = 100 / len(w)
    contractions = len(CONTRACTIONS.findall(text)) * per100
    person = len(PRONOUNS.findall(text)) * per100
    tells = 0
    names = []
    for s in lex["structures"]:
        try:
            n = len(re.compile(s["regex"], re.MULTILINE).findall(text))
        except re.error:
            continue
        if n:
            tells += n
            names.append(s["id"])
    bullets = [len(b.split()) for b in re.findall(r"(?m)^\s*[-*•]\s+(.+)$", text)]
    uniform = (len(bullets) >= 3 and statistics.pstdev(bullets) < 1.6)
    if len(w) < 40:
        # A one-line post ("Shipped it. 41 -> 67 signups.") often drops the
        # subject entirely. Rates over a dozen words are noise, so a short
        # post is judged on structural tells alone.
        score = clamp(100 - tells * 50)   # one tell in a short post blocks PASS
    else:
        score = (scale(contractions, human=3.0, machine=0.0) * 0.35
                 + scale(person, human=8.0, machine=1.0) * 0.35
                 + clamp(100 - tells * 22) * 0.30)
    if uniform:
        score -= 12
        names.append("uniform-bullets")
    detail = (f"{contractions:.1f} contractions, {person:.1f} personal pronouns "
              f"per 100 words, {tells} structural tell(s)")
    if names:
        detail += " [" + ", ".join(names[:4]) + "]"
    return clamp(score), detail


CHECKS = ["BURSTINESS", "SPECIFICITY", "SLOP DENSITY", "FINGERPRINT", "VOICE"]


def check_voice_match(text, profile):
    """How closely the draft follows the user's own habits (voice.py)."""
    score, posts = voice.match(text, profile)
    if score is None:
        return None, "n/a - draft too short to compare"
    advice = [c["advice"] for p in posts for c in p["checks"] if c["advice"]]
    if not advice:
        return score, f"matches your habits ({profile['posts']}-post profile)"
    return score, advice[0] + (f" (+{len(advice) - 1} more: voice.py match)" if len(advice) > 1 else "")


def run(text, lex, profile=None):
    body = URL_RE.sub(" ", text)          # links are not prose
    # Match on straight quotes, so "today’s" still hits the lexicon and
    # counts as a contraction. FINGERPRINT still sees the raw curly quotes.
    body = body.translate(QUOTES)
    results = {}
    results["BURSTINESS"] = check_burstiness(body)
    results["SPECIFICITY"] = check_specificity(body)
    results["SLOP DENSITY"] = check_slop(body, lex)
    results["FINGERPRINT"] = check_fingerprint(text)
    results["VOICE"] = check_voice(body, lex)
    if profile:
        results["VOICE MATCH"] = check_voice_match(text, profile)
    scores = [v[0] for v in results.values() if v[0] is not None]
    # The weakest check drags the verdict: a detector only needs one signal.
    overall = statistics.mean(scores) * 0.6 + min(scores) * 0.4
    verdict = "PASS" if overall >= 70 and min(scores) >= 55 else (
        "REVIEW" if overall >= 50 else "FLAGGED")
    return results, overall, verdict


def bar(score, width=24):
    filled = round(score / 100 * width)
    return "#" * filled + "." * (width - filled)


def render(results, overall, verdict, label=None, out=sys.stdout):
    title = "AI DETECTION PANEL" + (f"  -  {label}" if label else "")
    print("\n" + title, file=out)
    print("=" * max(len(title), 62), file=out)
    for name in results:
        score, detail = results[name]
        if score is None:
            print(f"  {name:<13} {'-' * 24}   n/a", file=out)
        else:
            print(f"  {name:<13} {bar(score)} {score:5.1f}", file=out)
        print(f"  {'':<13} {detail}", file=out)
    print("-" * 62, file=out)
    print(f"  {'HUMAN SCORE':<13} {bar(overall)} {overall:5.1f}   {verdict}", file=out)
    if verdict != "PASS":
        judged = [c for c in results if results[c][0] is not None]
        weakest = min(judged, key=lambda c: results[c][0])
        print(f"\n  Weakest signal: {weakest}. Fix that first.", file=out)
    print("", file=out)


def main():
    ap = argparse.ArgumentParser(description="Score how machine-written a draft looks.")
    ap.add_argument("input", nargs="?", default="-", help="file, or - for stdin")
    ap.add_argument("compare", nargs="?", help="second file, to show before/after")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--lexicon", default=LEX)
    ap.add_argument("--profile", help="voice profile from voice.py (default: ~/.claude/x)")
    ap.add_argument("--no-profile", action="store_true", help="skip the VOICE MATCH check")
    args = ap.parse_args()

    with open(args.lexicon, encoding="utf-8") as fh:
        lex = json.load(fh)
    profile = None
    if not args.no_profile:
        path = args.profile or voice.default_profile_path()
        if args.profile or os.path.exists(path):
            try:
                profile = voice.load_profile(path)
            except (OSError, ValueError) as e:
                if args.profile:          # asked for this file: that is an error
                    print(f"error: {e}", file=sys.stderr)
                    sys.exit(2)
                # The automatic profile is broken: score without it, but say so.
                print(f"warning: skipping VOICE MATCH: {e}", file=sys.stderr)
    def read(p):
        if p == "-":
            return sys.stdin.read()
        with open(p, encoding="utf-8") as fh:
            return fh.read()

    targets = [(args.input, read(args.input))]
    if args.compare:
        targets.append((args.compare, read(args.compare)))

    payload = []
    for name, text in targets:
        results, overall, verdict = run(text, lex, profile)
        payload.append({
            "source": name,
            "checks": {k: {"score": None if v[0] is None else round(v[0], 1), "detail": v[1]}
                       for k, v in results.items()},
            "human_score": round(overall, 1),
            "verdict": verdict,
        })

    if args.json:
        print(json.dumps(payload if args.compare else payload[0], indent=2))
        return

    for (name, text), p in zip(targets, payload):
        results, overall, verdict = run(text, lex, profile)
        render(results, overall, verdict, label=os.path.basename(name) if args.compare else None)
    if args.compare:
        a, b = payload
        delta = b["human_score"] - a["human_score"]
        print(f"  {a['human_score']:.1f} {a['verdict']}  ->  "
              f"{b['human_score']:.1f} {b['verdict']}   ({delta:+.1f})\n")

    sys.exit(0 if payload[-1]["verdict"] == "PASS" else 1)


if __name__ == "__main__":
    main()
