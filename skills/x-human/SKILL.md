---
name: x-human
description: >-
  Strip the machine fingerprint out of any X (Twitter) draft - em dashes, AI
  slop words, invisible characters, thread emoji - and score it against a
  panel of five generic checks plus a sixth, VOICE MATCH, that compares it with
  the user's own past posts. Use whenever text needs to sound human,
  when the user says humanize, "does this sound like AI", "remove the em
  dashes", "de-slop this", or before any X post, thread, reply, quote or DM is
  shown to the user.
---

# x-human

Three tools live in this folder and they all actually run. Use them. Do not
eyeball this.

```bash
python3 humanize.py draft.txt --report        # clean it, show what changed
python3 detect.py draft.txt                    # score it: 5 checks, 6 with a voice profile
python3 detect.py before.txt after.txt         # prove the delta
python3 voice.py build posts.txt               # learn the user's voice (once)
python3 voice.py match draft.txt               # every habit the draft breaks
```

On Windows, `python` instead of `python3`. Both scripts take `-` for stdin.

Both read `slop.json`: about 120 stock words and phrases with plain-English
replacements, 17 invisible character classes, 11 typographic substitutions,
and 15 structural tells, four of them specific to X. It is meant to be edited.
If the user has a word they always use that the lexicon strips, remove it
from the file.

## What gets fixed automatically

**1. Invisible characters.** Zero-width spaces and joiners, word joiners, soft
hyphens, byte-order marks, Unicode tag characters, non-breaking and narrow
spaces. A phone keyboard does not produce these. They survive copy-paste into
the X composer and they are invisible there too.

**2. Typography.** Em dash to comma, en dash to hyphen, curly quotes to
straight, ellipsis to three dots, bullet character to hyphen. On X the em dash
matters more than anywhere: posts are short, so one em dash is a large share
of the text, and people screenshot them to mock them.

**3. The slop lexicon.** delve, leverage, robust, seamless, "let's dive in",
"buckle up", "no fluff", "this changes everything" and the rest, each swapped
for a plain word, with capitalisation preserved.

**Never touched:** URLs, emails, `@handles`, `#hashtags`, `$CASHTAGS`, and
thread separators (`---` on its own line). A lexicon word inside `@robustdev`
stays exactly as it is.

## What does NOT get fixed automatically

Structural tells get **flagged, not rewritten**, because changing the shape of
a sentence needs judgement:

- "It's not just X, it's Y", "not only X but also Y", "It isn't about X. It's about Y."
- Rule-of-three triads
- Staged reveals: "The result?", "Here's why:" on a line of their own
- Thread announcements: "A thread", "🧵", "👇"
- Like/repost bait: "RT if", "like and repost"
- Reflex calls to action: "follow for more", "bookmark this"
- Rocket, fire, bulb, sparkle and dart emoji
- Hashtag walls (3 or more; X wants zero or one)
- Reflex engagement bait: "Thoughts?", "Agree?", "Who else?"
- Uniform sentence length and uniform bullet length

That list is your job. Rewrite each flagged line by hand, keeping the meaning,
then re-run `detect.py`.

## The voice profile: do this first

The five generic checks can only say a draft sounds like *a* person. To check
it sounds like *this* person, build a profile once from 15-50 of their own
posts, separated by `---`, or straight from their X analytics export:

```bash
python3 voice.py build posts.txt
python3 voice.py build --csv analytics.csv     # replies and reposts skipped
python3 voice.py show                          # what it learned
```

It measures habits that are easy to count and hard to fake: length, lines,
words per sentence, lowercase starts, all-lowercase posts, ending
punctuation, questions, exclamation marks, emoji, hashtags, numbers, em
dashes, contractions and first person. Only a strong habit (80%+ of posts
one way) is held against a draft. The profile is saved to
`~/.claude/x/voice_profile.json`; rebuild it every month or so.

Once it exists, `detect.py` loads it automatically and adds **VOICE MATCH**
as a sixth check. `voice.py match` lists every broken habit in plain words:
"You start 100% of posts in lowercase. This one starts with a capital." Fix
those by hand: they are the difference between a clean draft and the user's
draft. `--no-profile` turns the sixth check off for one run.

If the user has fewer than 5 posts, there is no profile. Say so and run the
five generic checks.

## The checks

`detect.py` scores each signal 0-100, higher is more human:

| check | what it measures | machine looks like |
| --- | --- | --- |
| BURSTINESS | sentence-length variation | every sentence the same length |
| SPECIFICITY | numbers, names, @handles per 100 words | abstract nouns, no figures |
| SLOP DENSITY | lexicon hits per 100 words | stock vocabulary |
| FINGERPRINT | invisible chars, em dashes, curly quotes per 1k chars | typographically perfect |
| VOICE | contractions, person, structural tells | no contractions, staged reveals |
| VOICE MATCH | the draft against the user's own habits (needs a profile) | right for someone, wrong for them |

**Short posts.** Most X posts are too short for some checks. A check that
cannot see enough text (under 4 sentences for burstiness, under 12 words for
specificity) shows `n/a` and is left out of the verdict. It does not score a
flat 50. Under 40 words, VOICE is judged on structural tells alone, and a
single tell is enough to block PASS: in a 15-word post, one "Thoughts?" is
the whole post.

**Threads.** Score the whole thread as one file, posts separated by `---`.
Then score post 1 on its own, because post 1 is all most people see.

The verdict weights the mean at 60% and the **weakest judged check** at 40%,
because a detector only needs one signal to fire. PASS needs 70+ overall with
no judged check below 55.

## Say this honestly

These are five local heuristics modelled on the signals public detectors key
on. They run entirely on the user's machine and nothing is uploaded. They are
**not** GPTZero, Originality, Copyleaks, Winston or Turnitin, they do not call
those services, and they cannot promise those verdicts. They are also not
X's ranking system, and nobody outside X knows exactly how it treats
machine-sounding text. Fixing what these checks measure makes a post read
better to people. That is the claim. Do not make a bigger one on the user's
behalf, and do not tell a user their text is undetectable.

## Order of operations

1. `humanize.py draft.txt -o clean.txt --report`
2. Read the structural flags. Rewrite those lines yourself.
3. `detect.py draft.txt clean.txt` to show the before and after. With a
   voice profile, fix every habit `voice.py match clean.txt` names.
4. If the verdict is not PASS, fix the weakest check named in the output and
   go again. Two rounds is normal. Five means the draft was written by
   formula, and the fix is a different draft, not more passes.
5. Show the user the cleaned text and the score. Never the score alone.
