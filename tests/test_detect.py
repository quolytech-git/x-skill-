import unittest

from _load import load, run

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
        code, out, _ = run("skills/x-human/detect.py", a, b)
        self.assertEqual(code, 0)
        self.assertIn("FLAGGED  ->", out)
        self.assertIn("PASS", out)


if __name__ == "__main__":
    unittest.main()
