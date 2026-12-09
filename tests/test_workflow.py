"""End to end, the way the skills run it: one X export in, a posted-and-logged
draft and an audit out. Every tool, in order, through the command line."""
import csv
import json
import os
import shutil
import tempfile
import unittest

from _load import path, run
from test_analyze import make_export


class Workflow(unittest.TestCase):
    def test_full_loop(self):
        home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home)
        env = {"X_AGENT_HOME": home}
        f = lambda name: os.path.join(home, name)  # noqa: E731

        def write(name, text):
            with open(f(name), "w", encoding="utf-8") as fh:
                fh.write(text)
            return f(name)

        # 1. The user's analytics export, with their casual voice in the post text.
        export = f("export.csv")
        make_export(export)
        with open(path("tests/fixtures/voice_casual.txt"), encoding="utf-8") as fh:
            voice_posts = [p.strip() for p in fh.read().split("\n---\n")]
        with open(export, encoding="utf-8", newline="") as fh:
            rows = list(csv.reader(fh))
        for row, text in zip(rows[1:], voice_posts):
            row[2] = text
        with open(export, "w", encoding="utf-8", newline="") as fh:
            csv.writer(fh).writerows(rows)

        # 2. Learn the voice and seed the log from the export.
        code, _, _ = run("skills/x-human/voice.py", "build", "--csv", export, env=env)
        self.assertEqual(code, 0)
        self.assertTrue(os.path.exists(f("voice_profile.json")))
        code, out, _ = run("skills/x-post/xlog.py", "import", export, env=env)
        self.assertIn("imported", out)

        # 3. A draft that repeats an old post is stopped.
        dup = write("dup.txt", "Killed the free plan last week. Churn went down, not up!")
        code, out, _ = run("skills/x-post/xlog.py", "check", dup, env=env)
        self.assertEqual(code, 1)
        self.assertIn("REPEAT", out)

        # 4. A fresh AI-ish draft: guard clear, humanized, still off-voice until rewritten.
        draft = write("draft.txt", "We delve into our new onboarding flow \u2014 it\u2019s 3 screens now, "
                                   "down from 7. Signups are up 23 this week.")
        code, out, _ = run("skills/x-post/xlog.py", "check", draft, "--hook", "2", env=env)
        self.assertEqual(code, 0)
        clean = f("clean.txt")
        code, _, err = run("skills/x-human/humanize.py", draft, "-o", clean, "--report", env=env)
        self.assertIn("EM DASH", err)
        self.assertIn("delve into", err)
        code, out, _ = run("skills/x-human/detect.py", clean, env=env)
        self.assertIn("VOICE MATCH", out)
        self.assertNotEqual(code, 0)                 # human, but not this user
        code, out, _ = run("skills/x-human/voice.py", "match", clean, env=env)
        self.assertEqual(code, 1)
        self.assertIn("lowercase", out)              # names the habits it broke
        self.assertIn("full stop", out)

        # 5. The rewrite in the user's own habits passes all six checks.
        final = write("final.txt", "new onboarding is 3 screens instead of 7. 23 more signups this week")
        code, out, _ = run("skills/x-human/detect.py", final, env=env)
        self.assertEqual(code, 0, out)
        self.assertIn("PASS", out)
        code, out, _ = run("skills/x-post/xcount.py", final, env=env)
        self.assertEqual(code, 0)

        # 6. A long version becomes a numbered thread that fits.
        long = write("long.txt", ("we rebuilt onboarding from 7 screens to 3. " * 6 + "\n\n") * 3)
        thread = f("thread.txt")
        code, _, _ = run("skills/x-post/xcount.py", long, "--split", "--number", "-o", thread, env=env)
        self.assertEqual(code, 0)
        code, out, _ = run("skills/x-post/xcount.py", thread, "--json", env=env)
        report = json.loads(out)
        self.assertTrue(report["ok"])
        self.assertGreater(len(report["posts"]), 1)

        # 7. Approved: log it. Now the same post is a repeat.
        code, _, _ = run("skills/x-post/xlog.py", "add", final, "--hook", "2", env=env)
        self.assertEqual(code, 0)
        code, _, _ = run("skills/x-post/xlog.py", "check", final, env=env)
        self.assertEqual(code, 1)
        code, out, _ = run("skills/x-post/xlog.py", "recent", "--days", "3", env=env)
        self.assertIn("#2 x1", out)

        # 8. The audit reads the same export and the same log.
        code, out, _ = run("skills/x-audit/analyze.py", export, "--followers", "2000", env=env)
        self.assertEqual(code, 0)
        self.assertIn("TOP 5", out)
        self.assertIn("OUTLIERS", out)


if __name__ == "__main__":
    unittest.main()
