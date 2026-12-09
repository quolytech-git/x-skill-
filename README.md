# The X agent skill

Twelve Claude skills that run an X (Twitter) account. Free, MIT, no signup, no
API key, nothing to connect.

One writes your posts from 21 hook formulas and counts them the way X counts.
One builds threads. One writes the replies you leave on bigger accounts,
which is where a small account's followers actually come from. One handles
the replies under your own posts. One scores your profile out of 100. One
plans the week: what to post, when, and whose posts to reply to.

And one is the humanizer. It strips the em dashes, the slop vocabulary, the
thread emoji and the invisible characters out of a draft, then scores what is
left on a five-check panel before you ever see it, plus a sixth check that
compares it with your own past posts.

Under the skills sit six Python tools that do the parts a model should not
do by feel: X's real character count, a thread splitter, a voice profile
learned from your posts, a repeat guard against everything you have posted,
and an analytics engine that tests what actually works for your account.

**Nothing gets posted until you say yes.** These skills write. You post.

## Install

In Claude Code, as a plugin:

```
/plugin marketplace add quolytech-git/x-skill-
/plugin install x-agent
```

Or copy the skills in yourself:

```bash
git clone https://github.com/quolytech-git/x-skill-.git
cp -r x-skill-/skills/x-* ~/.claude/skills/
```

Project-local instead of global: copy the same folders into your repo's
`.claude/skills/`. No Claude Code? Paste any single `SKILL.md` at the top of a
chat and it works as a mode. You lose the six Python tools, which are most
of the point of `/x-human`, `/x-audit` and the checks in `/x-post`, but
the rest works.

Then spend ten minutes on `templates/voice.md`. Copy it to
`~/.claude/x/voice.md` and fill it in, or paste ten of your own posts into
Claude and say "write my voice.md from these". Every skill reads that file.
Skip it and everything comes out sounding like everyone else.

## The twelve

| command | what it does |
| --- | --- |
| `/x-post` | One idea into a post. Three options from [21 formulas](skills/x-post/hooks.json), counted with `xcount.py`, humanized before you see it. |
| `/x-thread` | Threads. Outline first, then one idea per post, every post length-checked, post 1 scored on its own. |
| `/x-reply` | Replies and quote posts on other people's posts. Nine types, picked by what the post actually is. Never "This 👆". |
| `/x-mentions` | The replies under your own post. Sorts them into lead / substance / peer / support / quote / noise, then writes in that order. |
| `/x-profile` | Scores your profile against a [10-part rubric](skills/x-profile/rubric.json) out of 100, then rewrites bio, pin, header and name, biggest loss first. |
| `/x-plan` | The week: posts per day, one thread, the reply list, and when. Writes `~/.claude/x/plan.md`. |
| `/x-human` | The humanizer. Two scripts that actually run. See below. |
| `/x-repurpose` | One video, newsletter, transcript or LinkedIn post into a week of X posts and a thread. |
| `/x-dm` | The warm-up, the first DM, and the two follow-ups. Two. |
| `/x-inbox` | Triages DMs and message requests into lead / collab / peer / ask / spam / scam, and names the tell for every scam. |
| `/x-roundup` | Startup news for people who build in public. The week's biggest rounds, every figure checked against two sources, ten breakdown posts and a thread that each end on what a builder can take from it. |
| `/x-audit` | Post-mortem on what you have already posted. Ranks by follows per 1k impressions and engagement rate, not impressions. |

## The tools

Six Python scripts, standard library only, Python 3.9+. They run on your
machine, on your text, and nothing is uploaded. On Windows use `python`
instead of `python3`. Personal data (voice profile, post log) lives in
`~/.claude/x/`, or wherever `X_AGENT_HOME` points.

| tool | job |
| --- | --- |
| `x-post/xcount.py` | X's weighted character count, thread checks, thread splitter |
| `x-post/xlog.py` | post log and repeat guard |
| `x-human/humanize.py` | strips the machine fingerprint |
| `x-human/detect.py` | the scoring panel: 5 checks, 6 with a voice profile |
| `x-human/voice.py` | learns your habits from your posts, checks drafts against them |
| `x-audit/analyze.py` | reads your X analytics export, finds what works |

### xcount.py: count it the way X does

X does not count characters the way your editor does. Following X's
open-source twitter-text rules: every URL is 23 whatever its length, every
emoji is 2 (a skin-toned or family emoji is still 2), CJK characters are 2,
and Latin text is 1.

```bash
python3 skills/x-post/xcount.py draft.txt              # one post
python3 skills/x-post/xcount.py thread.txt             # posts separated by ---
python3 skills/x-post/xcount.py draft.txt --premium    # 25,000 limit, shows the "Show more" fold
```

```
THREAD  ·  3 posts  ·  limit 280
--------------------------------------------------------------
   1/3      68/280    ok    0 url, 0 emoji
   2/3      56/280    ok    1 url, 0 emoji
         ! 2 hashtags - zero or one on X
   3/3     300/280    OVER  0 url, 0 emoji
         ! OVER by 20
```

It also warns about a link in post 1 and more than one hashtag.

**Splitting a long draft into a thread:**

```bash
python3 skills/x-post/xcount.py long.txt --split --number -o thread.txt
```

It cuts at paragraph breaks first, then sentences, then words, keeps URLs
whole, keeps any `---` breaks you already made, and reserves room for `1/N`
so numbered posts still fit.

### voice.py: does it sound like you?

The generic checks can only tell you a draft sounds like *a* person. Build a
profile once from 15-50 of your own posts, or straight from your analytics
export:

```bash
python3 skills/x-human/voice.py build posts.txt           # posts separated by ---
python3 skills/x-human/voice.py build --csv export.csv    # replies and reposts skipped
python3 skills/x-human/voice.py match draft.txt
```

It learns habits that are easy to count and hard to fake: length, lines,
words per sentence, lowercase starts, all-lowercase posts, ending
punctuation, questions, exclamation marks, emoji, hashtags, numbers, em
dashes, contractions, first person. Only strong habits (80%+ of your posts)
are held against a draft, and every miss is said in plain words:

```
  draft     42.9
     - You start 100% of posts in lowercase. This one starts with a capital.
     - You write 100% of posts all lowercase. This one has capitals.
     - length (X characters): 138 here, yours usually run 47-67.
```

Once the profile exists, `detect.py` picks it up automatically as a sixth
check, VOICE MATCH. A clean, specific, human draft written in someone else's
style passes the five generic checks at 100 and drops to REVIEW on the sixth.

### xlog.py: the repeat guard

At one or two posts a day, every account repeats itself within a couple of
months. Every approved post is logged, and every new draft is checked
against the log before you see it:

```bash
python3 skills/x-post/xlog.py import export.csv          # seed with your history, once
python3 skills/x-post/xlog.py check draft.txt --hook 11
python3 skills/x-post/xlog.py add draft.txt --hook 11    # after you post it
python3 skills/x-post/xlog.py recent --days 14
```

```
REPEAT GUARD  ·  checked against 212 logged posts
  SAME IDEA   41% overlap with 2026-11-03. New angle, or skip it.
              "killed the free plan last week. churn went down, not up"
```

`REPEAT` (a near copy, exits 1), `SAME IDEA` (same ground, new words),
`SAME OPENER` (same first four words as a post this month) and `HOOK` (that
formula twice already this week).

### analyze.py: what actually works

```bash
python3 skills/x-audit/analyze.py export.csv --followers 2140
```

It reads the current and older X export formats, works out follows per 1k
impressions, engagement, bookmark, share and reply rates per post, and sets
one-off viral posts aside. Then it tests every trait (a number in it, a
question, a link, emoji, length, the hook formula from your log, day, hour)
against the rest with a permutation test, and says how sure it is:

```
WHAT THE DATA SAYS
  1. has a number: 6.02 vs 1.02 for the rest (5.9x). n=12 vs 18, p=0.001, strong

  Tested 8 patterns. At this many, about 1 could look 'likely' by chance; trust the strong ones.

  DO MORE   has a number
```

Under 10 posts it ranks and refuses to call patterns. Timing is always
reported last, because it is almost never the cause. Missing columns are
named, never estimated.

### humanize.py and detect.py: the humanizer

```bash
python3 skills/x-human/humanize.py draft.txt --report      # clean it, show every change
python3 skills/x-human/detect.py draft.txt                  # score it, five checks
python3 skills/x-human/detect.py before.txt after.txt       # prove the delta
```

**Removed automatically:**

- **Invisible characters.** Zero-width spaces and joiners, word joiners, soft
  hyphens, byte-order marks, Unicode tag characters, non-breaking and narrow
  spaces.
- **Typography.** Em dash to comma, en dash to hyphen, curly quotes to
  straight, ellipsis to three dots.
- **The lexicon.** About 120 stock words and phrases with plain replacements
  (delve, leverage, robust, "let's dive in", "buckle up", "game changer", "in
  today's fast-paced world"), with capitalisation preserved. It lives in
  [`slop.json`](skills/x-human/slop.json) and it is meant to be edited.

**Never touched:** URLs, `@handles`, `#hashtags`, `$CASHTAGS` and thread
separators.

**Flagged instead of fixed:** "It's not just X, it's Y", rule-of-three
groups, "Here's why:" reveal lines, thread announcements (🧵 👇),
like/repost bait, "follow for more", hashtag walls, reflex "Thoughts?", and
uniform sentence length. Changing the shape of a sentence needs judgement,
so those are handed back for a rewrite rather than mangled by a regex.

**The five checks**, scored 0-100, higher is more human:

| check | what it measures |
| --- | --- |
| BURSTINESS | sentence-length variation. Models write even. |
| SPECIFICITY | numbers, names and @handles per 100 words |
| SLOP DENSITY | lexicon hits per 100 words |
| FINGERPRINT | invisible characters, em dashes, curly quotes per 1,000 |
| VOICE | contractions, person, structural tells |

With a voice profile, VOICE MATCH joins as a sixth check (see `voice.py`
above). The verdict weights the mean at 60% and the **weakest check** at 40%,
because a detector only needs one signal to fire. Built for short posts: a
check that cannot see enough text shows `n/a` and stays out of the verdict
instead of dragging a 20-word post down, and in a short post a single
structural tell is enough to block PASS.

A typical AI draft:

```
In today's fast-paced world, AI isn't just a tool — it's a game changer. 🚀
I spent 30 days testing 12 tools so you don't have to.
Here's what I learned 🧵👇
#AI #productivity #tools #startup
```

```
  SLOP DENSITY  ........................   0.0    2 stock terms, 6.2 per 100 words
  FINGERPRINT   ........................   0.0    1 em dash, 5 curly quote
  VOICE         ........................   0.0    5 structural tells
  ------------------------------------------------------------
  HUMAN SCORE   #####...................  18.9   FLAGGED
```

After `humanize.py` alone, with the flagged lines still unrewritten:
**41.5 FLAGGED**. After rewriting the flagged lines by hand, with the same
facts: **84.7 PASS**. The script does the mechanical part. The part that
gets it to PASS is deliberately left to you.

## The fine print

**These skills do not post to X, and they should not.** Posting through the
API means a paid developer account, and automating the site with a browser
or a bot tool breaks X's automation rules and gets accounts limited or
suspended. Automated replies and bulk DMs are exactly what those rules
target. So every skill here ends the same way: a copy-ready block, and you
paste it.

**The five checks are local heuristics, not detector APIs, and not X's
algorithm.** They are modelled on the signals public detectors key on, and
they run entirely on your machine. They are not GPTZero, Originality,
Copyleaks, Winston or Turnitin, they do not call those services, and they
cannot promise those verdicts. Nobody outside X knows exactly how its ranking
treats machine-sounding text. Fixing what these checks measure makes a post
read better to people. That is the whole claim.

**The invisible-character pass is real and it is narrow.** It removes the
zero-width and format characters that end up in generated text and survive a
copy-paste. It is not a claim about defeating any watermarking scheme.

**Platform advice ages.** Posting times, link reach and what the algorithm
rewards change. The skills say so where it matters, and `/x-audit` on your
own numbers beats every rule in this pack.

**Nothing here invents facts.** No made-up metrics, clients, screenshots or
outcomes go under your name. If a draft needs a number you have not given,
it comes back with `{{your number}}` in it and a flag, every time.

## Tests

```bash
python -m unittest discover -s tests
```

103 tests, run on every push by GitHub Actions on Linux and Windows,
Python 3.9 and 3.12. Besides unit tests for every tool, two tests check
the pack as a whole:

- `test_skills.py` reads every `python3 ...` command in every SKILL.md and
  this README and checks the script exists and every flag and subcommand is
  real, checks every `#N Name` hook reference against `hooks.json`, and
  validates frontmatter, JSON and the plugin manifest. If the docs drift
  from the code, the build fails.
- `test_workflow.py` runs the whole loop through the command line: export ->
  voice profile -> seeded log -> repeat blocked -> humanize -> six-check
  detect -> rewrite passes -> thread split -> log -> audit.

## Files

```
skills/x-post/hooks.json         21 hook formulas: template, example, what it is for, how it gets ruined
skills/x-post/xcount.py          X's weighted character count, thread checks, thread splitter
skills/x-post/xlog.py            post log and repeat guard
skills/x-human/slop.json         the lexicon: ~120 terms, 17 invisible classes, 15 structural tells
skills/x-human/humanize.py       the three cleaning passes
skills/x-human/detect.py         the scoring panel, 5 checks + VOICE MATCH
skills/x-human/voice.py          learns your voice from your posts
skills/x-audit/analyze.py        the analytics engine
skills/x-profile/rubric.json     the 100-point profile score
templates/voice.md               your positions and limits. Fill this in first.
tests/                           unit, docs-consistency and end-to-end tests
```

## Credit

Modelled on [linkedin-agent-skill](https://github.com/Jakeschincariol/linkedin-agent-skill)
by Jake Schincariol (MIT). `humanize.py`, `detect.py` and `slop.json` are
adapted from that repo; the skills, hooks, rubric and `xcount.py` are written
for X.

## License

MIT. See [LICENSE](LICENSE).
