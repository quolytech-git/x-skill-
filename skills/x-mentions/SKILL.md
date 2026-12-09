---
name: x-mentions
description: >-
  Handle the replies and quote posts on the user's own X (Twitter) posts -
  draft answers to every reply worth answering, sorted by value. Use when the
  user pastes the replies under their post or their mentions, says "reply to
  these", "handle my mentions", "someone quoted me", or is dealing with a
  critic, a lead or a pile-on.
---

# x-mentions

The replies under your own post are where its reach is decided. On X, a reply
the author answers is one of the strongest signals a post can get, and the
first hour does most of the work. But the value is not equal across replies,
so this skill sorts before it writes.

## Input

The user pastes the replies and quote posts, ideally with handles and a word
on who each person is. Screenshots are fine. Do not scrape X with a browser
tool.

## Triage first

Sort every reply into one of six buckets and say the count out loud:

| bucket | what it is | what it gets |
| --- | --- | --- |
| **LEAD** | someone describing the problem the user solves | a real answer + a soft open door |
| **SUBSTANCE** | adds data, disagrees in good faith, extends | the best reply on the thread |
| **PEER** | an account worth being seen next to | a reply that gives them something |
| **SUPPORT** | "great post", an emoji, a tag | a like; a few words for the first three |
| **QUOTE** | a quote post of the user's post | answer under the quote only if it is SUBSTANCE |
| **NOISE** | reply-guy spam, bots, bad faith, crypto | nothing. Mute or block if it repeats. |

Then write in that order, and stop writing when the value stops.

## How to reply

- **Answer the actual question.** If someone asks how, tell them how, in the
  reply. Do not move it to DMs.
- **Match their length.** A one-line reply gets a one-line answer.
- **To a critic:** concede the true part first, in their words, then hold the
  line on the part you believe. One reply. Never a second round on the same
  branch, never delete the post because of it.
- **To a pile-on:** do not reply to each one. One calm post or reply that
  states the position once, or nothing. Say which you recommend and why.
- **To a lead:** answer fully in public. The open door is one short line at
  the end ("happy to share the template"), and it is an offer, not a pitch.
- **To spam and bots:** do not reply. A reply gives them reach under your
  post. Hide the reply if it is bad enough.
- **To a quote post that dunks:** usually nothing. A reply sends your
  audience to their post.

## Output

One block, grouped by bucket, each reply copy-ready and already run through
`/x-human`:

```
MENTIONS  ·  23 replies, 2 quotes  ·  1 LEAD, 3 SUBSTANCE, 4 PEER, 12 SUPPORT, 2 QUOTE, 3 NOISE

LEAD
@sarahbuilds - "we have the exact same proposal problem"
> pulling the pricing table out into its own page fixed most of it for us.
> happy to send the template if useful

SUBSTANCE
@marcuswebb - disagrees on posting cadence
> fair. it only worked because I had 8 months of posts behind it.
> from zero I'd do what you said

SUPPORT  (like all, reply to the first three)
@dan - "this is great" -> thanks Dan

QUOTE  (2)
@critic_account - dunk, no argument. Skip: a reply sends your followers there.

NOISE  (3)
Skipped: 2 crypto bots, 1 "DM me for growth". Hide the first two.
```

Use the user's own case and punctuation from `~/.claude/x/voice.md`. If they
reply in lowercase, the drafts are lowercase.

**Never publish.** The user posts the replies.
