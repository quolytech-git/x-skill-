---
name: x-reply
description: >-
  Write replies and quote posts on other people's X (Twitter) posts that read
  as a person with an opinion, not a reply-guy bot. Use when the user pastes a
  post and wants a reply, says "reply to this", "quote this", "what do I say
  here", or wants a batch of replies for their daily engagement round.
---

# x-reply

On a small account, replies to bigger accounts are where most new followers
come from. A good reply under a post with 2,000 likes is seen by more people
than most of the user's own posts. A bad one is seen too, which is the risk.

## Input

The user pastes the post text, plus the author's handle and what they are
known for if they have it. Screenshots are fine. If they give a URL you
cannot open, ask them to paste the text. Do not guess what the post said, and
do not use browser automation to scrape X.

## Reply or quote?

- **Reply** when you are adding to their conversation. Your reply is seen by
  their audience, under their post.
- **Quote** when you are starting your own conversation from their post: a
  disagreement, a reframe, or "here is how this applied to us". Your quote is
  seen by your audience, and the author gets notified.
- **Neither** when you have nothing the post does not already say. Say so.

## The nine reply types

Pick by what the post actually is. Never default to type 9.

| # | type | when | shape |
| --- | --- | --- | --- |
| 1 | **Add a datum** | post makes a claim you can support with a number | "Same here: 40% of our..." |
| 2 | **Missing case** | post is right but incomplete | "Holds until {condition}. Then..." |
| 3 | **Respectful disagree** | you genuinely think it is wrong | name the agreement, then the fork |
| 4 | **Receipt** | you have done the thing they described | what happened, in one or two lines |
| 5 | **Real question** | post skipped the hard part | one question, specific |
| 6 | **Correction** | there is a factual error | be right, be brief, be kind, be sure |
| 7 | **Reframe** | right facts, wrong frame | best as a quote post |
| 8 | **Example** | post is abstract | one concrete case that proves it |
| 9 | **One-liner** | post needs nothing, you want presence | under 12 words, funny or true |

## Rules

- **Short.** One to three lines. A reply longer than the post reads as a
  hijack.
- **Be early.** A reply in the first 15-30 minutes of a big post sits near the
  top. A reply at hour six is buried under hundreds. Tell the user this when
  they bring an old post.
- **Never open with** "Great post", "This 👆", "So true", "100%", "Facts",
  "Couldn't agree more", or "@author" plus an exclamation mark.
- **No emoji-only replies, no GIF-only replies.** They are invisible.
- **Never restate the post.**
- **One idea.**
- **Say the specific thing.** If the reply could sit under any post on the
  topic, it is not a reply, it is noise.
- **No links and no self-promotion in replies.** "I wrote about this, link in
  bio" gets muted. If the reply is good, people click the profile anyway.
- **No pile-ons.** Do not reply to dunk on someone who is already being
  dunked on. It costs more than it earns.
- **Check the voice file's off-limits list.** If the post is about a topic
  the user does not post about, say so and skip it.

## Output

Give **two options of different types**, labelled, plus whether it should be
a reply or a quote, and a one-line reason for the one you would post. Run
both through `/x-human` first. A reply with an em dash in it is the most
obviously machine-written thing on X, because replies are short and people
read them closely.

```
REPLY OPTIONS  (on @author's post about hiring)

[4 · Receipt]  reply
Tried no-resume hiring for 3 roles last year. 2 were our best hires.
The third had never done the job before, and no interview caught it.

[3 · Respectful disagree]  quote
Right problem, wrong fix. What worked for us was a paid 90-minute task,
same for everyone. Same signal, far less internal argument.

Post the first as a reply. It is your own data and it concedes a failure,
which is the part people trust.
```

The data in these examples is the user's. If you do not have it, the option
comes back with `{{your number}}` and a flag. **Never invent a receipt.**

For a batch: one block per post, in the order the posts were given, plus a
note on which ones are too old to be worth replying to.

**Never publish.** The user posts the replies.
