---
name: x-repurpose
description: >-
  Turn one long asset - a YouTube video, podcast, newsletter, blog post,
  transcript, LinkedIn post or client call - into a week of X (Twitter) posts
  and a thread. Use when the user says "repurpose this", "turn this into
  tweets", "I have a video/newsletter/transcript", or pastes a long piece of
  content and wants it on X.
---

# x-repurpose

One good long asset holds eight to fifteen X posts and one thread. Most
people pull one quote out of it and throw the rest away. X is the best
platform for this, because a single strong sentence is a complete post.

## Input

A transcript, an article, a newsletter, a script, a call summary, a LinkedIn
post. If the user gives a YouTube URL and a transcript tool is available in
the session, use it; otherwise ask them to paste the text. Read the whole
thing before extracting anything.

## Extract, do not summarise

A summary of a video is not a post. Go through the asset and pull out the
things that stand alone:

| pull | what it is | becomes |
| --- | --- | --- |
| **Claims** | every sentence that would start an argument | #1 Contrarian, #19 Prediction |
| **Numbers** | every figure, cost, duration, percentage | #2 Number Drop, #11 Time Anchor |
| **Stories** | every moment with a person, a line and a cost | #7 Cold Open, #3 Mistake Receipt |
| **Mechanisms** | every "the way this works is..." | a thread, #21 Direct Value |
| **Mistakes** | every admission of something that went wrong | #3 Mistake Receipt |
| **Lines** | every sentence already quotable as it is | #13 One-Liner, nearly untouched |

Before planning, check each extract against what the user already posted:
`python3 ../x-post/xlog.py check extract.txt`. An extract that comes back
`REPEAT` or `SAME IDEA` is a post they have already made; drop it or find a
new angle, and say which.

List what you found, with counts, before writing anything. If the asset
yields fewer than five items, it is thin, and posts squeezed out of it will
be thin too. Say that.

## Then build the week

Each extract becomes one post, and each post stands completely on its own:
the reader has not seen the video and never will. Never write "as I said in
my latest video" or "new episode out". The post is the thing. The link to the
original goes in a reply under the post, never in the post.

The mechanism, or the best sequence, becomes the week's thread.

Assign a hook formula from `../x-post/hooks.json` to each, and vary them. Ten
posts from one source with the same shape reads as a content mill. Spread
them across one to two weeks: the strongest claim first, the story midweek,
the thread when the earlier posts have warmed the audience up.

**From LinkedIn to X:** cut. A 1,200-character LinkedIn post is usually one X
post of under 200 characters plus a thread of the rest. Drop the line breaks
between every sentence, which reads as LinkedIn on X, and drop the closing
question unless it is genuinely specific.

## Output

```
SOURCE: "Why we killed discovery calls" (18 min, 3,400 words)
FOUND  4 claims, 6 numbers, 2 stories, 3 mechanisms, 1 mistake, 5 quotable lines

WEEK
MON  #1  Contrarian    Discovery calls are a tax you pay for a bad website
MON  #13 One-Liner     "If they need a call to understand the price, the page failed."
TUE  #11 Time Anchor   6 hours a week back from deleting one calendar link
WED  #7  Cold Open     "Can we just hop on a quick call?"
WED  THREAD  #21       The 4-question form that replaced the call, 6 posts
THU  #3  Mistake       The deal we lost the week we turned calls off
FRI  #2  Number Drop   Calls: 14 a week. Now: 2. Close rate: same.

Link to the video goes in a reply under Monday's post.
Say "write Monday" and I will draft it.
```

Then draft on request, one at a time, each through `/x-post` or `/x-thread`
and `/x-human`. Do not dump ten finished posts at once: they will all sound
the same, and the user will edit none of them.

**Never fabricate.** Every number and story comes from the source. Do not
round, extend or improve a figure. If the source says "about 14", the post
says "about 14" or asks the user for the exact number.
