import os
import shutil
import tempfile
import unittest

from _load import load, path, run

V = load("skills/x-human/voice.py")


def fixture(name):
    with open(path(f"tests/fixtures/{name}"), encoding="utf-8") as fh:
        return V.split_posts(fh.read())


CASUAL = V.build(fixture("voice_casual.txt"))
FORMAL = V.build(fixture("voice_formal.txt"))

CASUAL_DRAFT = "moved the signup button above the fold. 23 more trials this week"
FORMAL_DRAFT = ("We are delighted to share that our platform now supports enterprise single "
                "sign-on. This has been our most requested capability this year.")


class Features(unittest.TestCase):
    def test_measures_basic_habits(self):
        f = V.features("shipped it. 3 screens instead of 7 \U0001F680 #build")
        self.assertEqual(f["lower_start"], 1)
        self.assertEqual(f["ends_punct"], 0)
        self.assertEqual(f["emoji"], 1)
        self.assertEqual(f["hashtags"], 1)
        self.assertEqual(f["numbers"], 2)

    def test_rates_need_enough_words(self):
        self.assertIsNone(V.features("too short")["contractions"])
        self.assertIsNotNone(V.features("I'm " + "word " * 15)["contractions"])

    def test_urls_and_handles_are_not_prose(self):
        f = V.features("@Acme https://Example.com ok so this is all lowercase really")
        self.assertEqual(f["lower_start"], 1)
        self.assertEqual(f["all_lower"], 1)


class Build(unittest.TestCase):
    def test_learns_lowercase_habit(self):
        self.assertGreaterEqual(CASUAL["features"]["lower_start"]["rate"], 0.8)
        self.assertLessEqual(FORMAL["features"]["lower_start"]["rate"], 0.2)

    def test_learns_punctuation_habit(self):
        self.assertLessEqual(CASUAL["features"]["ends_punct"]["rate"], 0.2)
        self.assertGreaterEqual(FORMAL["features"]["ends_punct"]["rate"], 0.8)

    def test_learns_length_range(self):
        self.assertLess(CASUAL["features"]["length"]["median"],
                        FORMAL["features"]["length"]["median"])

    def test_refuses_too_few_posts(self):
        with self.assertRaises(ValueError):
            V.build(["one", "two"])


class Match(unittest.TestCase):
    def test_own_voice_matches(self):
        self.assertGreaterEqual(V.match(CASUAL_DRAFT, CASUAL)[0], 85)
        self.assertGreaterEqual(V.match(FORMAL_DRAFT, FORMAL)[0], 85)

    def test_other_voice_does_not(self):
        self.assertLess(V.match(FORMAL_DRAFT, CASUAL)[0], 60)
        self.assertLess(V.match(CASUAL_DRAFT, FORMAL)[0], 60)

    def test_advice_names_the_broken_habit(self):
        _, posts = V.match(FORMAL_DRAFT, CASUAL)
        advice = " ".join(c["advice"] or "" for c in posts[0]["checks"])
        self.assertIn("lowercase", advice)

    def test_thread_scored_per_post(self):
        score, posts = V.match(CASUAL_DRAFT + "\n---\n" + FORMAL_DRAFT, CASUAL)
        self.assertEqual(len(posts), 2)
        self.assertGreater(posts[0]["score"], posts[1]["score"])
        self.assertLess(score, posts[0]["score"])


class Cli(unittest.TestCase):
    def setUp(self):
        self.home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.home)
        self.env = {"X_AGENT_HOME": self.home}

    def test_build_show_match_roundtrip(self):
        code, out, _ = run("skills/x-human/voice.py", "build",
                           path("tests/fixtures/voice_casual.txt"), env=self.env)
        self.assertEqual(code, 0)
        self.assertTrue(os.path.exists(os.path.join(self.home, "voice_profile.json")))
        code, out, _ = run("skills/x-human/voice.py", "show", env=self.env)
        self.assertIn("starts in lowercase", out)
        code, out, _ = run("skills/x-human/voice.py", "match", "-", stdin=CASUAL_DRAFT, env=self.env)
        self.assertEqual(code, 0)
        self.assertIn("MATCH", out)
        code, out, _ = run("skills/x-human/voice.py", "match", "-", stdin=FORMAL_DRAFT, env=self.env)
        self.assertEqual(code, 1)
        self.assertIn("OFF-VOICE", out)

    def test_build_from_csv_skips_replies_and_reposts(self):
        csv_path = os.path.join(self.home, "export.csv")
        posts = fixture("voice_casual.txt")
        with open(csv_path, "w", encoding="utf-8", newline="") as fh:
            import csv
            w = csv.writer(fh)
            w.writerow(["Post id", "Post text", "Impressions"])
            for i, p in enumerate(posts):
                w.writerow([i, p, 100])
            w.writerow([98, "@someone thanks!", 5])
            w.writerow([99, "RT @other: something", 5])
        self.assertEqual(len(V.posts_from_csv(csv_path)), len(posts))
        code, _, _ = run("skills/x-human/voice.py", "build", "--csv", csv_path, env=self.env)
        self.assertEqual(code, 0)

    def test_build_from_csv_without_text_column_is_a_clean_error(self):
        bad = os.path.join(self.home, "bad.csv")
        with open(bad, "w", encoding="utf-8") as fh:
            fh.write("id,impressions\n1,100\n")
        code, _, err = run("skills/x-human/voice.py", "build", "--csv", bad, env=self.env)
        self.assertEqual(code, 2)
        self.assertNotIn("Traceback", err)
        self.assertIn("no text column", err)

    def test_match_without_profile_explains(self):
        code, _, err = run("skills/x-human/voice.py", "match", "-", stdin="hi", env=self.env)
        self.assertEqual(code, 2)
        self.assertIn("voice.py build", err)


if __name__ == "__main__":
    unittest.main()
