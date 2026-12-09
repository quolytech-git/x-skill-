---
name: x-dm
description: >-
  Write X (Twitter) DMs that get replies - the warm-up, the first message, and
  the follow-ups. Use when the user says "DM this person", "cold DM",
  "outreach message", "how do I follow up", or is reaching out to someone
  specific on X.
---

# x-dm

On X there is no connection note. A DM from a stranger lands in Message
Requests, which many people never open, and many accounts only accept DMs
from people they follow. So the first message is not the first step. Being a
name they recognise is.

## Before writing, get the specifics

Ask for, in one batched question:

1. **Who**: handle, what they do, and whether their DMs are open to the user.
2. **The hook**: the actual reason to reach out now. A post they wrote, a
   thing they shipped, a reply exchange the two already had. Not "they fit my
   ICP".
3. **What the user wants**: a conversation, a collab, a podcast slot, a sale.
   Be honest internally, even if the message does not lead with it.

If there is no specific reason to message this person today, say so. A DM
with no reason is what everyone else sends.

## Step 0: the warm-up

Before any DM, the user should have replied to the person's posts a few times
with something worth reading (`/x-reply`). Two or three good replies over a
week or two make the DM come from a name, not a stranger. If they follow back,
the DM lands in the main inbox instead of requests.

If the person's DMs are closed, the warm-up is the whole strategy. Say so and
do not suggest workarounds like tagging them in a post to ask for a DM.

## The first message

- **Two to four sentences.** It is a chat, not an email. No greeting line, no
  sign-off, no "I hope this finds you well".
- **Reference the specific thing**: their post, your reply exchange, the
  thing they shipped.
- **Give something before asking.** A number, a resource, an answer to a
  question they asked publicly, a bug you found in their product.
- **One ask, and make it small.** "Open to a 15-min call next week?" beats
  "let me walk you through our platform".
- **No link in message one** unless they asked for it. Links from strangers
  look like spam and some get filtered.
- **No voice notes or video to a stranger** unless they invite it.

```
saw your post about killing discovery calls. we did the same in March and
our close rate didn't move, which surprised me. wrote up the 4-question form
we use instead, want it?
```

## Follow-ups

Two. That is the number.

- **+4 days**: add something new. Never "just bumping this". If you have
  nothing new, you have no follow-up.
- **+10 days**: close the loop. Say you will stop, and mean it.

Then stop. Keep replying to their posts if the replies are genuinely good;
that is the long game. A third DM converts nobody.

## Never

- Never send automated or bulk DMs. X's automation rules prohibit automated
  DMs and bulk unsolicited messages, and accounts that do it get limited or
  suspended.
- Never fabricate a mutual connection, a shared past, or having read
  something the user has not read.
- Never copy-paste the same DM to a list. Every message in a batch must have
  its own specific reference, or it is spam.
- Never send many DMs to strangers in a short time. Accounts that do get
  rate-limited and flagged.
- Never pitch in message one.

## Output

The first message, both follow-ups with their dates, and a one-line note on
the warm-up if it has not happened yet. All of it run through `/x-human`.
Match the user's case and punctuation from `~/.claude/x/voice.md`; a DM in
perfect punctuation from someone who posts in lowercase reads as a template.

```
WARM-UP   not done: reply to 2-3 of their posts first. Drafts via /x-reply.
DM 1      [3 lines, above]
+4 days   the form itself, as a screenshot, plus one line on the result
+10 days  "last one from me - if it's ever useful the form's yours"
```

**The user sends every message.** This skill never sends anything.
