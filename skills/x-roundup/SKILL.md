---
name: x-roundup
description: >-
  Turn the latest startup news - the biggest funding rounds, launches and
  acquisitions of the last week or two - into X (Twitter) posts and a thread
  for people who build in public. Every fact checked against two sources,
  every post ending on what a builder can take from it. Use when the user
  says "startup roundup", "biggest raises this week", "top 10 startups",
  "funding news for builders", or wants news-driven posts for a build in
  public audience.
---

# x-roundup

Funding news is everywhere on X, and almost all of it is the same post:
"{Company} raised ${amount}. Congrats!" Nobody bookmarks that. People who
build in public follow accounts that tell them what the news means for
their own product. That is the only reason to post a roundup.

## 1. Research: get the facts right first

Use web search (extended mode) for the window the user asks about, default
the last 10 days. Search more than once: weekly round-ups (Crunchbase News is
the most reliable), "raises Series", "seed round", plus the user's niche.

Then verify **every company you keep** with a separate search:

- **Two independent sources** for the amount, the stage and the valuation.
  Prefer the company's own post, Crunchbase News, TechCrunch, Reuters,
  Axios, Bloomberg. Aggregators and auto-generated news sites are leads, not
  sources.
- **When sources disagree**, use the figure the company itself published,
  or write the safer form ("more than $3B", "reportedly") and note the
  conflict.
- **Drop anything you cannot confirm.** A wrong number in a post with your
  name on it costs more than a missing company.
- **Startups only.** Leave out public companies and old giants (a $10B
  round for a space company founded in 2000 is not startup news).
- **Keep the unusual fact.** Every round has an amount. The post comes from
  what is strange about it: no product yet, founded eight months ago, sells
  the outcome and not the robot, from Ghent and not San Francisco.

Write a facts table before any post: company, what it does in five words,
amount, stage, valuation, lead investors, date, the unusual fact, and two
source URLs. Show it to the user. This is the part they check.

## 2. The structure

### Single post: the Breakdown (one company)

```
Line 1   the number and the unusual fact             (hook #2 Number Drop or #10 Observation)
Line 2   what the company actually does, plainly
Line 3   the builder takeaway: one sentence, an opinion, clearly yours
```

The takeaway is the post. "Congrats to the team" is not a takeaway. "Second
time founders get paid for the first exit" is. It is an opinion, so write
it as one, never as a fact about the company.

### Thread: the Roundup (the whole list)

```
1        the total, the window, and the promise ("what each one tells builders")
2-11     one company per post, Breakdown shape, shortest version
12       the pattern across the list, counted ("6 of 10 sell to AI builders")
13       close: one question for builders, sources in a reply
```

Post 12 only counts what is in the table. "6 of 10 sell to AI builders" is
checkable. "AI is eating everything" is not a pattern, it is filler.

## 3. Rules for news posts

- **Exact figures as reported.** "$370M", not "~$400M". Use "more than"
  when the source does.
- **Names, not @handles**, unless the user confirms the handle. A wrong
  handle tags a stranger. Tagging the company to farm its attention breaks
  the `/x-post` rule on tagging big accounts.
- **No hype vocabulary.** "Massive", "insane", "huge news", "🚀": the
  humanizer strips or flags most of it anyway.
- **Never invent the inside story.** No guessed revenue, no guessed
  reasons for the round, no "sources say". If the company says it, say
  "the company says".
- **Date it.** News is stale in about 48 hours. Post the thread within a
  day of writing it, and say the window ("Nov 30 - Dec 8") in post 1.
- **Sources go in a reply** under the thread, not in it (links cut reach).

## 4. Run the checks

Each post and the thread go through the same tools as `/x-post`:

```bash
python3 ../x-post/xcount.py thread.txt
python3 ../x-post/xlog.py check thread.txt
python3 ../x-human/humanize.py thread.txt -o clean.txt --report
python3 ../x-human/detect.py clean.txt
```

Short news posts often show `n/a` for burstiness. That is expected. If the
user has a voice profile, VOICE MATCH applies here too: a roundup in someone
else's voice is still someone else's post.

## Output

1. The facts table with sources.
2. Ten single posts, each in its own block, with its xcount length.
3. The thread, post by post.
4. The sources reply, ready to paste under the thread.
5. The check results: lengths, human score, repeat guard.

Never publish. On "yes", log what the user posted:
`python3 ../x-post/xlog.py add thread.txt --type thread --hook 2`.
