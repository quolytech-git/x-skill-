import datetime
import json
import os
import shutil
import tempfile
import unittest

from _load import load, run

L = load("skills/x-post/xlog.py")
TODAY = datetime.date(2026, 12, 9)


def entry(text, days_ago=1, hook=None):
    return {"date": (TODAY - datetime.timedelta(days=days_ago)).isoformat(),
            "type": "post", "hook": hook, "text": text}


LOG = [
    entry("killed the free plan last week. churn went down, not up", 3, hook=2),
    entry("pricing page v3 is live. went from 41 to 67 signups a day", 5, hook=2),
    entry("nobody reads your docs. they read your error messages", 40),
]


def kinds(draft, hook=None):
    return [f["kind"] for f in L.check(draft, LOG, hook, today=TODAY)]


class Similarity(unittest.TestCase):
    def test_identical_is_one(self):
        self.assertEqual(L.similarity(LOG[0]["text"], LOG[0]["text"]), 1.0)

    def test_unrelated_is_low(self):
        self.assertLess(L.similarity("my stack is postgres and a cron job",
                                     "first $1k month took 14 months"), 0.2)

    def test_ignores_case_quotes_and_urls(self):
        a = "Nobody reads your docs. They read your error messages https://a.co/x"
        b = "nobody reads your docs. they read your error messages"
        self.assertEqual(L.similarity(a, b), 1.0)

    def test_lifted_sentence_inside_longer_post_counts(self):
        long = ("Some new context here about onboarding. " + LOG[2]["text"]
                + " And a closing line about support.")
        self.assertGreaterEqual(L.similarity(long, LOG[2]["text"]), L.REPEAT)


class Guard(unittest.TestCase):
    def test_near_copy_is_repeat(self):
        self.assertIn("REPEAT", kinds("we killed the free plan last week and churn went down, not up"))

    def test_same_idea_new_words_is_warning(self):
        k = kinds("removing our free plan made churn go down")
        self.assertIn("SAME IDEA", k)
        self.assertNotIn("REPEAT", k)

    def test_fresh_post_is_clear(self):
        self.assertEqual(kinds("spent the weekend rewriting onboarding emails in plain text"), [])

    def test_same_opener_recent_only(self):
        self.assertIn("SAME OPENER", kinds("pricing page v3 is getting a redesign with a calculator"))
        # 40 days old: outside the opener window
        self.assertNotIn("SAME OPENER", kinds("nobody reads your docs. a totally different point about tests"))

    def test_hook_overuse(self):
        self.assertIn("HOOK", kinds("a fresh post about something else entirely", hook=2))
        self.assertNotIn("HOOK", kinds("a fresh post about something else entirely", hook=5))


class Cli(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.home)
        self.env = {"X_AGENT_HOME": self.home}
        self.log = os.path.join(self.home, "log.jsonl")

    def x(self, *args, stdin=None):
        return run("skills/x-post/xlog.py", *args, stdin=stdin, env=self.env)

    def test_add_then_check_blocks_repeat(self):
        code, out, _ = self.x("add", "-", "--hook", "11", stdin="writing a proposal took 5 hours, now 20 minutes")
        self.assertEqual(code, 0)
        with open(self.log, encoding="utf-8") as fh:
            e = json.loads(fh.readline())
        self.assertEqual((e["hook"], e["type"]), ("11", "post"))
        code, out, _ = self.x("check", "-", stdin="Writing a proposal took 5 hours. Now 20 minutes!")
        self.assertEqual(code, 1)
        self.assertIn("REPEAT", out)
        code, out, _ = self.x("check", "-", stdin="totally unrelated thought about hiring")
        self.assertEqual(code, 0)
        self.assertIn("clear", out)

    def test_empty_draft_is_not_logged(self):
        for empty in ("", "   \n\n", "---\n---\n"):
            code, _, err = self.x("add", "-", stdin=empty)
            self.assertEqual(code, 2)
            self.assertIn("empty", err)
        self.assertFalse(os.path.exists(self.log))

    def test_thread_is_logged_as_thread(self):
        self.x("add", "-", stdin="one\n---\ntwo\n---\nthree")
        with open(self.log, encoding="utf-8") as fh:
            e = json.loads(fh.readline())
        self.assertEqual((e["type"], e["posts"]), ("thread", 3))

    def test_recent_lists_hooks(self):
        self.x("add", "-", "--hook", "3", stdin="a mistake post")
        code, out, _ = self.x("recent")
        self.assertIn("#3 x1", out)

    def test_import_csv_dedupes_and_skips_reposts(self):
        csv_path = os.path.join(self.home, "a.csv")
        with open(csv_path, "w", encoding="utf-8", newline="") as fh:
            fh.write("Post id,Date,Post text\n1,2026-11-01,first post\n2,2026-11-02,second post\n"
                     "3,2026-11-03,RT @x: not mine\n4,2026-11-04,@bob a reply\n")
        code, out, _ = self.x("import", csv_path)
        self.assertIn("imported 3", out)
        code, out, _ = self.x("import", csv_path)
        self.assertIn("imported 0", out)

    def test_bad_log_line_is_skipped(self):
        with open(self.log, "w", encoding="utf-8") as fh:
            fh.write("not json\n[1, 2]\n{\"date\": \"2026-12-01\"}\n{\"text\": null}\n"
                     + json.dumps(entry("valid post here")) + "\n")
        self.assertEqual(len(L.read_log(self.log)), 1)
        code, out, err = self.x("check", "-", stdin="valid post here")
        self.assertNotIn("Traceback", err)
        self.assertIn("REPEAT", out)


if __name__ == "__main__":
    unittest.main()
