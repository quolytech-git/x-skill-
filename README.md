# The X agent skill

Eleven Claude skills that run an X (Twitter) account. Free, MIT, no signup, no
API key, nothing to connect.

One writes your posts from 21 hook formulas and counts them the way X counts.
One builds threads. One writes the replies you leave on bigger accounts,
which is where a small account's followers actually come from. One handles
the replies under your own posts. One scores your profile out of 100. One
plans the week: what to post, when, and whose posts to reply to.

And one is the humanizer. It strips the em dashes, the slop vocabulary, the
thread emoji and the invisible characters out of a draft, then scores what is
left on a five-check panel before you ever see it.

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
chat and it works as a mode. You lose the three Python tools, which are most
of the point of `/x-human` and the length check in `/x-post`, but the rest
works.

Then spend ten minutes on `templates/voice.md`. Copy it to
`~/.claude/x/voice.md` and fill it in, or paste ten of your own posts into
Claude and say "write my voice.md from these". Every skill reads that file.
Skip it and everything comes out sounding like everyone else.

## The eleven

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
| `/x-audit` | Post-mortem on what you have already posted. Ranks by follows per 1k impressions and engagement rate, not impressions. |

## The tools

Three Python scripts, no dependencies. They run on your machine, on your
text, and nothing is uploaded. On Windows use `python` instead of `python3`.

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

The verdict weights the mean at 60% and the **weakest check** at 40%,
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

## Files

```
skills/x-post/hooks.json         21 hook formulas: template, example, what it is for, how it gets ruined
skills/x-post/xcount.py          X's weighted character count, post and thread
skills/x-human/slop.json         the lexicon: ~120 terms, 17 invisible classes, 15 structural tells
skills/x-human/humanize.py       the three cleaning passes
skills/x-human/detect.py         the five-check panel
skills/x-profile/rubric.json     the 100-point profile score
templates/voice.md               your voice profile. Fill this in first.
```

## Credit

Modelled on [linkedin-agent-skill](https://github.com/Jakeschincariol/linkedin-agent-skill)
by Jake Schincariol (MIT). `humanize.py`, `detect.py` and `slop.json` are
adapted from that repo; the skills, hooks, rubric and `xcount.py` are written
for X.

## License

MIT. See [LICENSE](LICENSE).
