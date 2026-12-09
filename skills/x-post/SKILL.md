---
name: x-post
description: >-
  Write an X (Twitter) post from a raw idea using 21 hook formulas, in the
  user's own voice, counted the way X counts and humanized so it does not read
  as AI. Use whenever the user wants a tweet, an X post, a hook, "post about
  X", "turn this into a tweet", or asks for post options. Produces three
  options, one finished post, and a copy-ready block that is never published
  without an explicit yes.
---

# x-post

Turns one raw idea into an X post that sounds like the person who posted it.

## Before you write

1. Read `~/.claude/x/voice.md` if it exists. That file is the user's voice
   profile: how they talk, what they never say, who they are talking to,
   whether they have Premium. If it does not exist, ask for **ten of their own
   past posts**, infer the voice from those, and write the file. Do not skip
   this and do not invent a voice. Lowercase, no-punctuation posters exist,
   and a correctly punctuated draft in their name sounds like a stranger.
2. Read `hooks.json` in this folder. All 21 formulas, with templates, filled
   examples, what each is for, and how each one usually gets ruined.
3. If the idea is thin, like "post about AI", do not pad it. Ask one batched
   question: what happened, to whom, and what did it cost or return. A post
   needs one specific true thing. Get it before writing.
4. If the idea has more than one point, or steps, it is a thread. Hand it to
   `/x-thread` and say so.

## The shape

On X the hook is usually the whole post. People decide in the time it takes
to read one line, and most of them never tap anything.

```
Standard post   one idea, 280 weighted characters. Most good ones use 80-200.
                Line breaks are free and they make a post look shorter.
Long post       Premium only. Write it as a standard post that happens to
                continue: the first ~280 characters must work alone, because
                that is all the timeline shows before "Show more".
Image post      the image is the proof, the text is why to look at it.
```

What earns reach on X is replies, and above all replies the author answers,
plus reposts, quotes and bookmarks. Likes are the weakest signal. So a post
is built to get a specific reply, not a nod.

## The loop

**1. Pick three options, not one.** Run the idea through `hooks.json` and
choose the three formulas that genuinely fit it. Different formulas, not three
versions of one. Each option is a finished post, not just a first line. Show
them numbered and say which you would ship and why, in one sentence.

**2. Tighten the chosen one.** Cut the first word. Try cutting the first
sentence. Swap any adjective for a number. Read it as someone who does not
follow the user.

**3. Count it.** Save it to a file and run the counter. Do not count by eye:
a URL is always 23, an emoji is 2, and CJK characters are 2.

```bash
python3 xcount.py draft.txt              # add --premium for long posts
```

If it is over and cannot be cut without losing the point, it is a thread:
`xcount.py draft.txt --split` cuts it at paragraph and sentence breaks, and
`/x-thread` takes it from there.

**4. Check it is not a repeat.** At one or two posts a day, accounts repeat
themselves without noticing. Run the guard against everything already
logged:

```bash
python3 xlog.py check draft.txt --hook 11
```

- `REPEAT` (exits 1): a near copy of an earlier post. Do not show it. Write a
  different post, or tell the user and ask if the repeat is deliberate.
- `SAME IDEA`: same ground, different words. Show it, but say which earlier
  post it overlaps and suggest a new angle.
- `SAME OPENER`: same first four words as a recent post. Change the opening.
- `HOOK`: this formula was used twice already this week. Pick another.

**5. Humanize it.** Run it through `/x-human` (`../x-human/humanize.py` and
`detect.py`) before showing it. Every post from this skill ships humanized.
On a post this short, one em dash or one "Thoughts?" is the whole tell. If a
voice profile exists, `detect.py` also scores VOICE MATCH; fix every habit
`../x-human/voice.py match draft.txt` names before showing the draft.

**6. Print the block.** Copy-ready, in a fenced block, exactly as it should be
pasted. Then, underneath:

```
POST READY
hook:      #11 Time Anchor
length:    96/280 (xcount)
humanizer: 2 artefacts stripped, human score 91 PASS
voice:     96 MATCH (profile of 40 posts)
repeats:   clear (checked 212 logged posts)
post at:   Tue 9:10am ET (from your plan)
first hour: stay on for 30-60 minutes and answer every real reply

Reply "yes" to log it, or tell me what to change.
```

**7. Never publish.** This skill produces text. The user posts it. On "yes",
log it, so the repeat guard and `/x-audit` have a history to work from:

```bash
python3 xlog.py add draft.txt --type post --hook 11
```

The first time, if the user has an X analytics export, seed the log with
their history so the guard knows what they have already said:
`python3 xlog.py import analytics.csv`.

## Rules that make the difference

- **One idea per post.** If the draft has two, you have two posts. Say so.
- **Numbers over adjectives.** "$4,200" beats "a lot". If the user has not
  given you a number, ask for one rather than writing around the hole.
- **No engagement bait.** "Thoughts?", "Agree?", "RT if", "Like if" are
  dead, and X treats bait as low quality. If there is a question, it is one
  only this post could ask.
- **Zero or one hashtag.** Hashtags on X are for joining a live event or a
  real community tag, not for reach.
- **Links go in a reply.** Posts with outbound links have tended to get less
  reach on X. Post the text, then reply to yourself with the link, and say so
  in the receipt. If the link is the whole point, use an image of what is
  behind it in the post.
- **No thread announcement.** Never "🧵", "A thread", or "👇".
- **Do not tag big accounts to get their attention.** Tagging someone who is
  not part of the story reads as begging and can get the post muted.
- **Never fabricate.** No invented metrics, clients, revenue or screenshots
  under the user's name, even as a placeholder. If a number is needed and
  unknown, leave `{{your number}}` in the draft and flag it.

## Example

```
/x-post we built an internal tool that cut proposal time from 5 hours to 20 min
```

```
OPTIONS
1. #11 Time Anchor
   Writing a proposal used to take me 5 hours. Now it takes 20 minutes.
   The other 4 hours 40 were {{what they actually went on}}.

2. #12 Comparison
   Hiring someone to write proposals vs one weekend building our own tool.
   The weekend won. {{proposals sent with it so far}} proposals later.

3. #2 Number Drop
   5 hours. 20 minutes. Same proposal, same quality, one internal tool.

Shipping #1: the ratio is believable and the second line is the story,
once you fill it in.

FLAG  2 placeholders. I will not guess what the 4h40 went on or how many
      proposals you have sent. Tell me and I will finish the post.
```
