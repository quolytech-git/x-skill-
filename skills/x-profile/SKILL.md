---
name: x-profile
description: >-
  Score an X (Twitter) profile out of 100 against a 10-part rubric and rewrite
  the parts that lose points - bio, pinned post, header, display name, link.
  Use when the user says "optimize my profile", "score my X profile", "rewrite
  my bio", "what should I pin", or pastes their profile and asks how it reads.
---

# x-profile

An X profile is not a resume and not a landing page. Most people reach it
from a reply they liked, and they decide whether to follow in about five
seconds, from the bio, the pinned post and the first few posts below it.

## Input

Ask the user to paste: display name, handle, bio, website and location, the
pinned post, and their five most recent posts. Ask whether they have a header
image and what is on it. A screenshot of the top of the profile covers most
of it. Do not log into X on their behalf.

Read `~/.claude/x/voice.md` if it exists. The bio has to promise what the
voice file says they post about.

## Score it

Read `rubric.json` in this folder. Ten items, 100 points, each with what full
marks looks like. Score every item, show the table, and give the total. Be
honest: most profiles land in the 30s and 40s on the first pass, and a
generous score is useless.

```
PROFILE SCORE  44/100
  bio              6/20   job titles only, no reader, no proof
  pinned post      0/15   a 2023 giveaway
  recent posts     5/12   3 of 5 are reposts
  header           2/10   stock mountain photo
  clarity          4/9    bio says marketing, posts are about football
  ...
```

## Then rewrite, in this order

Fix in descending order of points lost. Do not rewrite everything at once:
the user has to actually change each of these.

**1. Bio (160 characters).** What works: `{who it is for} + {what they get}
+ {one proof}`. Not "Founder | Builder | Dad". Not "Helping X do Y", which
every second bio now opens with. Give three options and count each one with
`../x-post/xcount.py` (bios count like posts).

**2. Pinned post.** Pick from the user's own posts if one already did well;
that beats writing something new. If none fits, write one with `/x-post` or
`/x-thread`: who they are, what they post, one piece of proof. Pinned posts
get read cold, so it must make sense with no context.

**3. Header.** One line of positioning or one product, readable on a phone.
Describe the layout and the line of text; do not generate a fake screenshot
of a product or a result.

**4. Display name.** Real name, plus an optional short descriptor that people
search for.

**5. Link and location.** One link. If the user has many, recommend the one
that matters and point it at a page that works on a phone.

**6. Recent posts and consistency.** A rewrite cannot fix these. Say what
would: hand the user to `/x-plan` for a posting rhythm.

## Output

Score table, then the rewrites as copy-ready blocks in fix-first order, each
one already run through `/x-human`. Re-score at the end and show the delta
honestly: if the rewrite gets to 78 and not 98, say 78, and say what the
remaining points need (usually recent posts, a real header and a pinned post
that performed, none of which a rewrite can create).

**Never fabricate.** The bio's proof is a real number or a real product from
the user or the voice file. If there is none, the bio comes back with
`{{your proof}}` and a flag.
