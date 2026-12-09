import unittest

from _load import load, path, run

D = load("skills/x-human/detect.py")
with open(D.LEX, encoding="utf-8") as _fh:
    LEX = D.json.load(_fh)

AI = ("In today\u2019s fast-paced world, AI isn\u2019t just a tool \u2014 it\u2019s a game changer. \U0001F680\n\n"
      "I spent 30 days testing 12 tools so you don\u2019t have to.\n\n"
      "Here\u2019s what I learned \U0001F9F5\U0001F447\n\n#AI #productivity #tools #startup\n")
HUMAN = ("Spent 30 days testing 12 AI writing tools on real client work.\n\n"
         "Kept 2. The other 10 were slower than me with a template.\n\n"
         "The one that stuck cut first drafts from 90 minutes to 25, and I still rewrite "
         "the opening by hand every time.\n\n"
         "Which tool are you paying for that you've stopped opening?\n")


class Verdicts(unittest.TestCase):
    def test_ai_draft_is_flagged(self):
        _, score, verdict = D.run(AI, LEX)
        self.assertEqual(verdict, "FLAGGED")
        self.assertLess(score, 30)

    def test_human_rewrite_passes(self):
        _, score, verdict = D.run(HUMAN, LEX)
        self.assertEqual(verdict, "PASS")
        self.assertGreater(score, 75)

    def test_curly_apostrophes_still_hit_lexicon(self):
        res, _, _ = D.run(AI, LEX)
        self.assertIn("in today's fast-paced world", res["SLOP DENSITY"][1])

    def test_short_post_checks_are_na_not_50(self):
        res, score, verdict = D.run("Shipped it for @acme. Signups 41 to 67 a day.", LEX)
        self.assertIsNone(res["BURSTINESS"][0])
        self.assertEqual(verdict, "PASS")

    def test_one_tell_in_short_post_blocks_pass(self):
        _, _, verdict = D.run("It is not just a tool, it is a mindset. Thoughts?", LEX)
        self.assertNotEqual(verdict, "PASS")

    def test_decimal_points_do_not_split_sentences(self):
        self.assertEqual(D.sentences("It raised $1.5B at a $2.2B valuation. Then it hired 3.5x more people."),
                         ["It raised $1.5B at a $2.2B valuation.", "Then it hired 3.5x more people."])

    def test_urls_do_not_count_as_words(self):
        a = D.check_specificity("word " * 20)[0]
        b = D.check_specificity("word " * 20 + "https://example.com/" + "a/" * 40)[0]
        self.assertEqual(a, b)


class Cli(unittest.TestCase):
    def test_compare_and_exit_codes(self):
        import os, tempfile
        d = tempfile.mkdtemp()
        a, b = os.path.join(d, "a.txt"), os.path.join(d, "b.txt")
        for name, text in ((a, AI), (b, HUMAN)):
            with open(name, "w", encoding="utf-8") as fh:
                fh.write(text)
        code, out, _ = run("skills/x-human/detect.py", a, b, env={"X_AGENT_HOME": d})
        self.assertEqual(code, 0)
        self.assertIn("FLAGGED  ->", out)
        self.assertIn("PASS", out)


class VoiceMatch(unittest.TestCase):
    """The sixth check: the draft against the user's own voice profile."""

    @classmethod
    def setUpClass(cls):
        V = load("skills/x-human/voice.py")
        with open(path("tests/fixtures/voice_casual.txt"), encoding="utf-8") as fh:
            cls.profile = V.build(V.split_posts(fh.read()))

    OWN = "moved the signup button above the fold. 23 more trials this week"
    # Specific and human, so the five generic checks pass it, but written with
    # capitals and full stops by someone who posts in lowercase fragments.
    OTHER = ("Moved our signup button above the fold on Tuesday. Trials went from 41 to "
             "64 this week, which I did not expect.")

    def test_no_profile_means_five_checks(self):
        res, _, _ = D.run(self.OWN, LEX)
        self.assertNotIn("VOICE MATCH", res)
        self.assertEqual(len(res), 5)

    def test_own_voice_passes_with_sixth_check(self):
        res, _, verdict = D.run(self.OWN, LEX, self.profile)
        self.assertEqual(len(res), 6)
        self.assertGreaterEqual(res["VOICE MATCH"][0], 85)
        self.assertEqual(verdict, "PASS")

    def test_human_but_not_you_is_blocked(self):
        # Clean, human-sounding text in someone else's voice passes the five
        # generic checks but fails the sixth.
        _, _, generic = D.run(self.OTHER, LEX)
        res, _, verdict = D.run(self.OTHER, LEX, self.profile)
        self.assertEqual(generic, "PASS")
        self.assertNotEqual(verdict, "PASS")
        self.assertIn("lowercase", res["VOICE MATCH"][1])

    def test_broken_profile_never_crashes(self):
        import os, shutil, tempfile
        home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home)
        bad = os.path.join(home, "voice_profile.json")
        for content in ("{not json", "[1, 2]", "{}"):
            with open(bad, "w", encoding="utf-8") as fh:
                fh.write(content)
            # automatic: warn and score with five checks
            code, out, err = run("skills/x-human/detect.py", "-", stdin=self.OWN, env={"X_AGENT_HOME": home})
            self.assertNotIn("Traceback", err)
            self.assertIn("skipping VOICE MATCH", err)
            self.assertNotIn("VOICE MATCH", out)
            # explicit --profile: a clean error
            code, _, err = run("skills/x-human/detect.py", "-", "--profile", bad, stdin=self.OWN)
            self.assertEqual(code, 2)
            self.assertNotIn("Traceback", err)
            code, _, err = run("skills/x-human/voice.py", "match", "-", "--profile", bad, stdin=self.OWN)
            self.assertEqual(code, 2)
            self.assertNotIn("Traceback", err)

    def test_cli_autoloads_profile_and_no_profile_skips_it(self):
        import json, os, shutil, tempfile
        home = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, home)
        with open(os.path.join(home, "voice_profile.json"), "w", encoding="utf-8") as fh:
            json.dump(self.profile, fh)
        env = {"X_AGENT_HOME": home}
        code, out, _ = run("skills/x-human/detect.py", "-", stdin=self.OTHER, env=env)
        self.assertIn("VOICE MATCH", out)
        self.assertEqual(code, 1)
        code, out, _ = run("skills/x-human/detect.py", "-", "--no-profile", stdin=self.OTHER, env=env)
        self.assertNotIn("VOICE MATCH", out)
        self.assertEqual(code, 0)


if __name__ == "__main__":
    unittest.main()
