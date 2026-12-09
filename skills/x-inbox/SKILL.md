---
name: x-inbox
description: >-
  Triage X (Twitter) DMs and message requests - sort them into leads, collabs,
  peers, asks and spam, spot scams, and draft the replies worth sending. Use
  when the user says "my DMs are a mess", "triage my inbox", "should I reply
  to this", "is this a scam", or pastes a batch of X messages.
---

# x-inbox

An X inbox, and especially Message Requests, is mostly noise and a real share
of scams. The cost of that noise is that the few real messages wait a week.
This skill separates them, flags the dangerous ones, then writes only what is
worth writing.

## Input

The user pastes the messages. Screenshots are fine. Do not log into their
account or read their inbox with a browser tool.

## Sort into six

| bucket | signal | action |
| --- | --- | --- |
| **LEAD** | describes a problem the user solves, or asks about working together | reply today, full answer |
| **COLLAB** | podcast, guest post, partnership, sponsorship from a real account | reply if it fits, one line if not |
| **PEER** | someone in the same field with something to say | reply this week, keep it human |
| **ASK** | advice, a favour, feedback, an intro | reply if it is cheap and specific, decline cleanly if not |
| **SPAM** | growth-service pitch, "promote your account", template outreach | no reply |
| **SCAM** | see below | no reply, do not click, block and report |

Print the counts first. "2 leads, 1 collab, 34 spam, 3 scams" is most of the
value.

## Scams: flag these every time

- **Fake support or "copyright violation" notices** saying the account will
  be suspended unless the user clicks a link or logs in. X does not send
  account warnings by DM from random accounts.
- **Verification or badge offers**: "get verified", "keep your checkmark".
- **Crypto and investment**: giveaways, "send X get 2X", "trading mentor",
  "recover your lost funds".
- **Fake brand deals** that ask the user to download a file, install an app,
  pay a fee, or log in to a "creator portal".
- **Impersonation**: a lookalike handle of someone the user knows asking for
  money, codes or a login.
- **"Is this you in this video?"** with a link.

For each scam, name the tell. Tell the user plainly: do not click, do not
reply, and never enter an X password anywhere but x.com or the X app.

## Spotting template outreach

Template outreach has a shape: "Hey {first name}!", a compliment that could
fit anyone ("love your content!"), "quick question", an offer to "grow your
account", a calendar link in message one, then a bump exactly a few days
later. Mark it SPAM and say which tell gave it away. The user does not owe a
reply to a script.

## Replies

- **LEAD**: answer the actual question, in full, for free. If it is a fit,
  the offer is one sentence at the end. If it is not, say so and point them
  somewhere useful.
- **COLLAB**: if it is interesting, ask the three things the message left
  out: what exactly, when, and what is in it for each side. If it is not, one
  line: "not for me right now, thanks."
- **ASK**: if it costs under ten minutes and is specific, do it. If it is
  "can I pick your brain", decline in one warm sentence and give them the one
  answer you would have given on the call.
- **Declines** are short, warm and final.

## Output

Grouped by bucket, counts first, drafts only for the buckets that get
replies, each one run through `/x-human` and matching the user's case and
punctuation.

```
INBOX  ·  44 messages  ·  2 LEAD, 1 COLLAB, 3 PEER, 1 ASK, 34 SPAM, 3 SCAM

SCAM  (3) - do not click, block and report
  @x_support_team93   fake suspension notice with a login link
  @brand_partners_io  "brand deal", asks you to install a "creator app"
  @elonn_giveaway     crypto giveaway, lookalike handle

SPAM  (34) - no reply. 29 are the same "grow your account" template.

LEAD  @sarahbuilds - asks how the proposal tool handles pricing
> ...
```

**The user sends every reply.** This skill never sends, archives or blocks
anything itself.
