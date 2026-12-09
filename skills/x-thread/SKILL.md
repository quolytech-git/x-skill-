---
name: x-thread
description: >-
  Build an X (Twitter) thread - the opening post that earns the tap, one idea
  per post, the close, and a length check on every post. Use when the user
  says "thread", "write a thread", "turn this into a thread", "tweetstorm", or
  has a list-shaped or step-shaped idea that would die as a single post.
---

# x-thread

A thread is X's long-form format, and it works when the idea has
**sequence**: steps, a story with beats, a list where each item earns its own
post, a breakdown of something real. It fails when it is one claim cut into
pieces. If that is what the user has, say so and hand them to `/x-post`.

## Before you write

Read `~/.claude/x/voice.md` (see `/x-post` if it is missing) and
`../x-post/hooks.json`. Post 1 uses a formula from there: #5 List Promise,
#21 Direct Value, #2 Number Drop and #7 Cold Open are the usual fits.

## Structure

5-12 posts. Under 5 is a long post. Over 12 and almost nobody reaches the end,
so the end has to be worth less than the start.

```
1        HOOK      a complete post on its own. Promise + proof, no "🧵".
                   Most people only see this one, so it must be worth a like
                   even if they never open the rest.
2        STAKE     why this matters, or the context in one or two lines.
3-N      ONE IDEA PER POST. Each one should make sense if it is quoted
                   alone, because people quote single posts out of threads.
N+1      RECAP     the whole thing in one post. This is the one that gets
                   bookmarked and screenshotted.
LAST     CLOSE     one action: follow for the next one, reply with X, or the
                   link. One. A link goes here, never in post 1.
```

## Post rules

- **Post 1 does 80% of the work.** Write five versions of it. Pick the one
  with a number in it.
- **Every post under 280 weighted characters**, unless the user has Premium
  and asks for long posts. Shorter is better: 150-250 reads fastest.
- **Numbering is optional.** `1/` style numbering tells the reader where they
  are and how much is left. Leave it off if the user never uses it. Never
  `1/🧵`.
- **No filler posts.** "Let's get into it." and "Here's what I found:" are
  not posts. Cut them and the thread gets better.
- **Proof in the middle.** An image, a screenshot or a number around post 3
  or 4 keeps people reading. Mark it `[image: what it shows]` in the draft;
  the user adds the real one. Never describe a screenshot that does not exist.
- **No hashtags inside the thread.** One at most, in post 1, only if it is a
  live event.

## Write it as one file

Separate posts with a line containing only `---`. That file is what the
checks read:

```bash
python3 ../x-post/xcount.py thread.txt              # every post under the limit
python3 ../x-post/xlog.py check thread.txt          # not a repeat of an old thread
python3 ../x-human/humanize.py thread.txt -o clean.txt --report
python3 ../x-human/detect.py thread.txt clean.txt    # whole thread
python3 ../x-human/voice.py match clean.txt          # per post, if a profile exists
```

**Starting from a long draft?** Do not cut it by hand. The splitter cuts at
paragraph breaks first, then sentences, never mid-sentence, keeps URLs whole
and leaves any `---` breaks already there:

```bash
python3 ../x-post/xcount.py draft.txt --split -o thread.txt
python3 ../x-post/xcount.py draft.txt --split --number -o thread.txt   # adds 1/N
```

Then edit the result: the splitter makes every post fit, but it cannot make
every post stand alone. Rewrite any post that only makes sense after the one
before it.

Then save post 1 on its own and run `detect.py` on it too. A thread can pass
as a whole while post 1, the only one most people read, still has a tell.

## Output

First the outline: one line per post, so the user can see the whole shape in
ten seconds and cut before anything is written. Write the full thread only
after they approve the outline. Then:

```
THREAD READY  ·  8 posts
hook:      #21 Direct Value
lengths:   all under 280 (longest: post 4, 262)
humanizer: 7 artefacts stripped, thread 84 PASS, post 1 88 PASS
images:    post 3 needs [image: the before/after signup chart]
link:      goes in post 8, not post 1

Reply "yes" to log it, or tell me which post to change.
```

Then each post in its own fenced block, numbered, so the user can copy them
one at a time into X's composer.

**Never publish.** The user posts the thread. On "yes", log it:
`python3 ../x-post/xlog.py add thread.txt --hook 21` (logged as a thread
automatically, because it has `---` breaks).

**Never fabricate.** Steps the user has not done, results they did not get
and screenshots they do not have stay out. Missing numbers come back as
`{{your number}}` with a flag.
