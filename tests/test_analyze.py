import csv
import datetime
import json
import os
import random
import shutil
import tempfile
import unittest

from _load import load, run

A = load("skills/x-audit/analyze.py")

HEADER = ["Post id", "Date", "Post text", "Impressions", "Likes", "Replies", "Reposts",
          "Bookmarks", "New follows", "Profile visits"]


def make_export(path, n_number=12, n_generic=18, viral=True, replies=4, seed=1):
    """Posts with a number get ~6 follows per 1k; generic posts ~1. Planted on purpose."""
    rng = random.Random(seed)
    rows, start = [], datetime.date(2026, 9, 1)
    i = 0
    for k in range(n_number):
        imp = rng.randint(1500, 4000)
        rows.append([i, (start + datetime.timedelta(days=i)).isoformat(),
                     f"went from {rng.randint(10, 90)} to {rng.randint(100, 300)} signups after change {k}",
                     imp, imp // 40, imp // 200, imp // 400, imp // 300,
                     round(imp * rng.uniform(5, 7) / 1000), imp // 50])
        i += 1
    for k in range(n_generic):
        imp = rng.randint(1500, 4000)
        rows.append([i, (start + datetime.timedelta(days=i)).isoformat(),
                     f"consistency beats talent when building something people want, thought {chr(97 + k)}",
                     imp, imp // 45, imp // 300, imp // 500, imp // 600,
                     round(imp * rng.uniform(0.5, 1.5) / 1000), imp // 90])
        i += 1
    if viral:
        rows.append([i, (start + datetime.timedelta(days=i)).isoformat(),
                     "AI won't replace you, a person using AI will",
                     900000, 12000, 800, 3000, 900, 200, 1500])
        i += 1
    for k in range(replies):
        rows.append([i, (start + datetime.timedelta(days=i)).isoformat(),
                     f"@someone good point, we saw the same {k}", 300, 3, 1, 0, 0, 0, 5 + k])
        i += 1
    rows.append([i, "2026-12-01", "RT @other: not mine", 100, 1, 0, 0, 0, 0, 0])
    with open(path, "w", encoding="utf-8", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(HEADER)
        w.writerows(rows)


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.dir)
        self.csv = os.path.join(self.dir, "export.csv")


class Parsing(Base):
    def test_numbers(self):
        self.assertEqual(A.number("1,234"), 1234)
        self.assertEqual(A.number("1.2K"), 1200)
        self.assertEqual(A.number("3M"), 3_000_000)
        self.assertIsNone(A.number(""))

    def test_dates_new_and_old_formats(self):
        self.assertEqual(A.parse_date("Mon, Dec 08, 2025"), (datetime.date(2025, 12, 8), None))
        self.assertEqual(A.parse_date("2023-01-05 14:30 +0000"), (datetime.date(2023, 1, 5), 14))
        self.assertEqual(A.parse_date("2026-09-01")[0], datetime.date(2026, 9, 1))

    def test_old_export_column_names(self):
        with open(self.csv, "w", encoding="utf-8", newline="") as fh:
            fh.write("Tweet id,Tweet text,time,impressions,engagements,retweets,replies,likes,"
                     "user profile clicks\n1,hello world,2023-01-05 14:30 +0000,1000,50,2,3,40,9\n")
        rows, found = A.read_csv(self.csv)
        self.assertEqual(rows[0]["engagements"], 50)
        self.assertEqual(rows[0]["reposts"], 2)
        self.assertEqual(rows[0]["profile_visits"], 9)
        self.assertEqual(rows[0]["hour"], 14)

    def test_requires_text_and_impressions(self):
        with open(self.csv, "w", encoding="utf-8", newline="") as fh:
            fh.write("a,b\n1,2\n")
        with self.assertRaises(ValueError):
            A.read_csv(self.csv)


class Metrics(unittest.TestCase):
    def test_exact_math(self):
        row = {"impressions": 1000, "likes": 10, "replies": 5, "reposts": 2, "bookmarks": 3,
               "follows": 4}
        m = A.compute(row, followers=2000)
        self.assertAlmostEqual(m["engagement_rate"], 0.02)
        self.assertAlmostEqual(m["follows_per_1k"], 4.0)
        self.assertAlmostEqual(m["bookmark_rate"], 0.003)
        self.assertAlmostEqual(m["share_rate"], 0.002)
        self.assertAlmostEqual(m["reply_ratio"], 0.5)
        self.assertAlmostEqual(m["reach_multiple"], 0.5)

    def test_engagements_column_wins_when_present(self):
        self.assertAlmostEqual(A.compute({"impressions": 100, "engagements": 7, "likes": 1})
                               ["engagement_rate"], 0.07)


class Audit(Base):
    def audit(self, **kw):
        make_export(self.csv, **kw)
        rows, _ = A.read_csv(self.csv)
        return A.analyze(rows)

    def test_finds_the_planted_pattern(self):
        res = self.audit()
        self.assertEqual(res["metric"], "follows_per_1k")
        f = next(f for f in res["patterns"] if f["trait"] == "has a number")
        self.assertEqual(f["confidence"], "strong")
        self.assertGreater(f["lift"], 3)
        self.assertLess(f["p"], 0.01)

    def test_viral_post_is_an_outlier_not_a_lesson(self):
        res = self.audit()
        self.assertEqual(len(res["outliers"]), 1)
        self.assertIn("AI won't replace you", res["outliers"][0]["text"])
        self.assertFalse(any("AI won't" in r["text"] for r in res["top"] + res["bottom"]))

    def test_top_five_are_the_number_posts(self):
        res = self.audit()
        self.assertTrue(all("signups" in r["text"] for r in res["top"]))
        self.assertTrue(all("consistency" in r["text"] for r in res["bottom"]))

    def test_replies_and_reposts_are_separated(self):
        res = self.audit()
        self.assertEqual(res["replies"], 4)
        self.assertEqual(res["posts"], 31)        # 12 + 18 + viral, RT dropped
        self.assertEqual(res["replies_summary"]["top_by_profile_visits"][0]["profile_visits"], 8)

    def test_too_few_posts_ranks_only(self):
        res = self.audit(n_number=3, n_generic=3, viral=False, replies=0)
        self.assertEqual(res["patterns"], [])

    def test_no_pattern_in_noise(self):
        # Same text shape for everyone, follows random: nothing should be strong.
        res = self.audit(n_number=0, n_generic=30, viral=False)
        self.assertFalse([f for f in res["patterns"] if f["confidence"] == "strong"
                          and not f["timing"]])

    def test_timing_is_reported_last(self):
        res = self.audit()
        flags = [f["timing"] for f in res["patterns"]]
        self.assertEqual(flags, sorted(flags))

    def test_hooks_matched_from_log(self):
        make_export(self.csv)
        rows, _ = A.read_csv(self.csv)
        log = [{"hook": "2", "text": r["text"]} for r in rows if "signups" in r["text"]]
        res = A.analyze(rows, log_entries=log)
        self.assertTrue(all(r["traits"]["hook"] == "#2" for r in res["top"]))
        self.assertTrue(any(f["trait"] == "hook: #2" for f in res["patterns"]))

    def test_metric_needing_missing_column_is_refused(self):
        with open(self.csv, "w", encoding="utf-8", newline="") as fh:
            fh.write("text,impressions,likes\n" + "".join(f"post {i},100,{i}\n" for i in range(12)))
        rows, _ = A.read_csv(self.csv)
        self.assertEqual(A.analyze(rows)["metric"], "engagement_rate")
        with self.assertRaises(ValueError):
            A.analyze(rows, metric="follows_per_1k")


class Cli(Base):
    def test_text_report(self):
        make_export(self.csv)
        code, out, _ = run("skills/x-audit/analyze.py", self.csv, "--log", os.path.join(self.dir, "none"))
        self.assertEqual(code, 0)
        for needle in ["TOP 5", "BOTTOM 5", "OUTLIERS", "has a number", "strong", "DO MORE", "REPLIES"]:
            self.assertIn(needle, out)

    def test_json_report(self):
        make_export(self.csv)
        code, out, _ = run("skills/x-audit/analyze.py", self.csv, "--json", "--followers", "2000",
                           "--log", os.path.join(self.dir, "none"))
        data = json.loads(out)
        self.assertIn("reach_multiple", data["metrics_available"])

    def test_replies_only_export_says_so(self):
        with open(self.csv, "w", encoding="utf-8", newline="") as fh:
            fh.write("Post text,Impressions,Profile visits\n@a thanks,100,4\n@b agreed,50,1\n")
        code, out, _ = run("skills/x-audit/analyze.py", self.csv, "--log", os.path.join(self.dir, "none"))
        self.assertEqual(code, 0)
        self.assertIn("only replies", out)
        self.assertNotIn("TOP 5", out)
        self.assertIn("REPLIES", out)

    def test_bad_file_exits_2(self):
        with open(self.csv, "w", encoding="utf-8") as fh:
            fh.write("a,b\n1,2\n")
        code, _, err = run("skills/x-audit/analyze.py", self.csv)
        self.assertEqual(code, 2)
        self.assertIn("impressions", err)


if __name__ == "__main__":
    unittest.main()
