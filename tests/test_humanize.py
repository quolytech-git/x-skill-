import unittest

from _load import load, run

H = load("skills/x-human/humanize.py")
LEX = H.load_lexicon()


def clean(text):
    return H.humanize(text, LEX)


class Passes(unittest.TestCase):
    def test_strips_invisible_characters(self):
        out, rep = clean("he\u200bllo\u00a0world\ufeff")
        self.assertEqual(out.strip(), "hello world")
        self.assertTrue(rep["invisible"])

    def test_strips_unicode_tag_smuggling(self):
        out, _ = clean("hi" + "".join(chr(0xE0000 + ord(c)) for c in "secret"))
        self.assertEqual(out.strip(), "hi")

    def test_em_dash_and_curly_quotes(self):
        out, _ = clean("It works \u2014 \u201cmostly\u201d, it\u2019s fine")
        self.assertEqual(out.strip(), "It works, \"mostly\", it's fine")

    def test_lexicon_replaces_and_keeps_case(self):
        out, rep = clean("Leverage it. We leverage it.")
        self.assertEqual(out.strip(), "Use it. We use it.")
        self.assertEqual(rep["lexical"][0]["count"], 2)

    def test_protects_urls_handles_hashtags_cashtags(self):
        src = "@leverage #robust $DELVE https://x.com/robust/leverage"
        out, rep = clean(src)
        self.assertEqual(out.strip(), src)
        self.assertEqual(rep["lexical"], [])

    def test_thread_separator_survives(self):
        out, _ = clean("one post\n---\ntwo post\n")
        self.assertIn("\n---\n", out)


class Structures(unittest.TestCase):
    def flags(self, text):
        return {f["name"] for f in clean(text)[1]["structures"]}

    def test_flags_not_just(self):
        for t in ["AI isn't just a tool, it's a mindset.",
                  "It is not just a tool, it is a mindset.",
                  "It's not only speed, it's focus."]:
            self.assertTrue(any("not just" in f for f in self.flags(t)), t)

    def test_flags_x_tells(self):
        f = " | ".join(self.flags("New thread \U0001F9F5\U0001F447\nRT if you agree\nfollow for more\n#a #b #c"))
        for needle in ["Thread announcement", "Like/repost bait", "follow/bookmark", "Hashtag wall"]:
            self.assertIn(needle, f)

    def test_structures_are_flagged_not_rewritten(self):
        src = "It is not just a tool, it is a mindset."
        out, _ = clean(src)
        self.assertEqual(out.strip(), src)


class Cli(unittest.TestCase):
    def test_stdin_report(self):
        code, out, err = run("skills/x-human/humanize.py", "-", "--report",
                             stdin="We delve into it \u2014 fast.\n")
        self.assertEqual(code, 0)
        self.assertIn("We look at it, fast.", out)
        self.assertIn("HUMANIZE REPORT", err)


if __name__ == "__main__":
    unittest.main()
