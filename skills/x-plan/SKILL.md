---
name: x-plan
description: >-
  Build the week on X (Twitter) - what to post, when to post it, and whose
  posts to reply to. Use when the user says "plan my week", "what should I
  post", "content calendar", "I have nothing to tweet about", or wants a
  posting schedule and a reply list.
---

# x-plan

The control room. Everything else in this pack executes; this decides what
gets executed. Run it once a week, on the same day.

## Input

Read `~/.claude/x/voice.md` if it exists, and see what already went out:

```bash
python3 ../x-post/xlog.py recent --days 14
```

The plan should not repeat a theme from the last fortnight, and it should
spread the hook formulas: the `hooks:` line shows which ones are overused. If
the user ran `/x-audit`, put the formulas and traits it marked strong into
more slots. If they do not exist, ask
for four things and write them down:

1. What the user sells or builds, and for whom.
2. The two or three themes they want to be known for. On X, fewer is better:
   people follow an account for one reason.
3. What actually happened this week: a number, a mistake, a thing they
   shipped, a customer conversation, an argument. This is where posts come
   from.
4. Ten to thirty accounts worth being seen next to.

## The shape of a week on X

X rewards volume more than LinkedIn does, but not volume of anything. The
working default for a small account:

| what | how many | job |
| --- | --- | --- |
| **Original posts** | 1-2 a day, weekdays | the core: one idea each |
| **Thread** | 1 a week | the long-form proof; becomes a pin candidate |
| **Replies on others' posts** | 10-20 a day | where new followers actually come from |
| **Quote posts** | 2-3 a week | your take on what your niche is discussing |
| **Replies on own posts** | all real ones, first hour | where reach is decided |

Mix original posts across the week, never two of the same type back to back:

| type | share | job |
| --- | --- | --- |
| **Proof** | 2 per week | something that happened, with a number |
| **Opinion** | 2 per week | a position that could lose followers |
| **Teach** | 2 per week | one thing the reader can do today |
| **Build log** | 2 per week | what you are working on right now, with a stake |
| **Story** | 1 per week | a scene, a line of dialogue, a cost |
| **Offer** | 1 per fortnight | what you sell, said plainly, no apology |

For each slot give the type, the specific angle drawn from what actually
happened this week, and the hook number from `../x-post/hooks.json`. Not a
topic, an angle. "AI" is not a plan. "The proposal tool that saved 4h40 and
what those hours actually went on" is a post.

## When to post

Post when the audience is awake and scrolling, in **their** timezone. For a
US tech audience, weekday mornings 8-10am ET and lunchtime are the working
default, with a second window in the early evening. A global audience
spreads it out.

But say this plainly: **timing matters far less than whether the post is
good and whether the user is there to answer replies for the first hour.** A
great post at a bad time beats a bad post at a good time, and a post the
user cannot follow up on is half wasted. Schedule posts for hours when they
can stay around.

## Who to reply to

Build a list of 15, split three ways:

- **8 reach**: accounts with the audience the user wants, who post often, in
  the niche. Reply in the first 30 minutes or the reply is buried.
- **5 peers**: same size, same field. This group replies back, quotes, and
  becomes the user's first real audience.
- **2 buyers**: people who could actually buy. Reply for weeks before any DM,
  and never pitch in a reply.

The block: 20-30 minutes of replies before posting. Replies warm up the
account's reach for the post that follows, and a profile visit from a reply
lands on a fresh post.

## Output

```
WEEK OF SEP 8
MON  8:30am  BUILD LOG  #14 Hot Status    - launching the template on Thursday
     1:00pm  TEACH      #18 Steal This    - the 4-line cold email
TUE  8:30am  PROOF      #11 Time Anchor   - proposals 5h -> 20min
     THREAD  #21 Direct Value             - how the proposal tool works, 7 posts
WED  9:00am  OPINION    #1 Contrarian     - build in public is overrated
...

DAILY  20-30 min of replies before the first post, from the list below.

REPLY LIST
reach  @a, @b, @c, @d, @e, @f, @g, @h
peers  @i, @j, @k, @l, @m
buyers @n, @o

Say "write Monday" and I will draft it with /x-post.
```

Write this to `~/.claude/x/plan.md` so `/x-post` can read the slot times.

**Never fabricate** an angle. If nothing happened this week, the plan has
fewer posts, and says so. Ask what happened; do not invent it.
