---
name: x-audit
description: >-
  Post-mortem on what the user has already posted on X (Twitter) - which posts
  actually worked, why, and what to stop doing. Use when the user pastes their
  X analytics or past posts and asks "what's working", "why did this flop",
  "read my analytics", "audit my tweets", or wants to know what to double down
  on.
---

# x-audit

The only honest source of what works for an account is that account. Every
rule in every X growth guide, including the ones in this pack, is a guess
until the user's own last 50 posts say otherwise.

## Input

Ask for whichever the user has:

- The analytics export, if their account has one (X Analytics, content tab,
  export). CSV.
- Or a screenshot of each post's analytics: impressions, likes, replies,
  reposts, bookmarks, profile visits, follows.
- Or just the posts with their like and reply counts, which is enough for a
  first pass.

## Run the engine on a CSV

If the user has the export, do not do the maths by hand. Run:

```bash
python3 analyze.py export.csv                     # add --followers 2140 for reach multiple
python3 analyze.py export.csv --json              # to work with the numbers
```

It reads the current and the older X export formats, works out every metric
below per post, sets one-off viral posts aside so they do not skew the
averages, separates replies from posts, and links each post to its hook
formula through the `xlog.py` log (`~/.claude/x/log.jsonl`). Then it compares
every trait (a number in it, a question, a link, emoji, length, hook, day,
hour) against the rest with a permutation test, and labels each result
strong, likely or weak. It does not report patterns from fewer than 10
posts, and it puts timing last.

Present its output; do not recompute it. Add judgement on top: why the
strong patterns might hold, and what to test next. If the export lacks a
column (no follows, no bookmarks), the engine says so. Do not estimate the
missing numbers.

Screenshots or pasted counts only: do the maths below by hand, show the
working, and say that the sample is too small for patterns if it is.

## What to actually measure

Raw impressions mostly measure follower count and luck. Compute these
instead, and show the working:

| metric | how | what it tells you |
| --- | --- | --- |
| **Engagement rate** | engagements / impressions | whether the post earned its reach |
| **Reply ratio** | replies / likes | whether it started a conversation or got a nod |
| **Bookmark rate** | bookmarks / impressions | whether it was useful enough to keep |
| **Share rate** | (reposts + quotes) / impressions | whether people put their name on it |
| **Follows per 1k** | new follows / impressions x 1000 | whether the post sells the account. The one that matters most for growth |
| **Reach multiple** | impressions / follower count | whether it travelled past the existing audience |

Rank by follows per 1k and engagement rate, not impressions. A post with
1,800 impressions and 14 follows beat the one with 40,000 impressions and 3.

**Replies count too.** If the user exported replies as well as posts, audit
them separately: which accounts' threads did their replies get the most
profile visits from? That is the reply list for `/x-plan`.

## Then find the pattern

With the top 10 and bottom 10 side by side, look for what actually separates
them, and be willing to conclude something the user will not like:

- Hook formula. Which numbers from `../x-post/hooks.json` are in the top 10?
- Format: text only, image, video, thread, quote, long post.
- Length.
- Theme. Posts off the user's main theme often get likes and zero follows.
- Did the user answer replies in the first hour?
- Links in the post versus in a reply.
- Day and time: check this **last**, and only if the rest shows nothing. It
  is almost never the cause, and it is where people want it to be.

State each finding as a claim with the evidence attached, and say how
confident it is. With 50 posts you can see a pattern; with 8 you cannot, and
you should say that instead of inventing one. One viral post is an outlier,
not a strategy: call it out and look at the rest without it.

## Output

```
AUDIT  ·  62 posts  ·  Jun 12 - Sep 5  ·  2,140 followers

TOP 5 BY FOLLOWS PER 1K
  6.8  #3  Mistake      "$18,000 is what skipping a contract cost me"   3,100 imp
  5.2  #2  Number Drop  "400 cold DMs. 11 replies. 2 customers."        4,400 imp
  ...

BOTTOM 5
  0.1  #13 One-Liner    "AI won't replace you, a person using AI will"  38,000 imp
  ...

WHAT THE DATA SAYS
1. Posts with your own numbers: 4.9 follows per 1k vs 0.8 for everything
   else. n=14. Strongest signal, and it is not close.
2. Generic AI one-liners get impressions and nothing else. 3 of your bottom
   5. They reach people who will never follow you.
3. Threads: 2 of 4 in the top 10. Small sample, worth one a week.

STOP   generic AI takes
START  a number in every proof post
TEST   threads weekly for 4 weeks, then re-audit
```

Then offer `/x-plan` to build next week around what worked.

**Never fabricate.** Every number in the audit comes from what the user
pasted. If a metric is missing (no bookmarks, no follows), say it is missing
and audit without it. Do not estimate it.
