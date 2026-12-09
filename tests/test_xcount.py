import os
import tempfile
import unittest

from _load import load, run

X = load("skills/x-post/xcount.py")


class Weighting(unittest.TestCase):
    def w(self, text):
        return X.count(text)["weighted"]

    def test_latin_is_one(self):
        self.assertEqual(self.w("hello"), 5)
        self.assertEqual(self.w("a" * 280), 280)

    def test_any_url_is_23(self):
        self.assertEqual(self.w("https://example.com/a/very/long/path/that/goes/on/and/on"), 23)
        self.assertEqual(self.w("see example.com now"), 4 + 23 + 4)

    def test_emoji_are_two_including_sequences(self):
        self.assertEqual(self.w("\U0001F44D"), 2)                              # thumbs up
        self.assertEqual(self.w("\U0001F44D\U0001F3FD"), 2)                    # + skin tone
        self.assertEqual(self.w("\U0001F468\u200d\U0001F469\u200d\U0001F467"), 2)  # family ZWJ
        self.assertEqual(self.w("\U0001F1FA\U0001F1F8"), 2)                    # flag
        self.assertEqual(self.w("1\ufe0f\u20e3"), 2)                           # keycap

    def test_cjk_is_two(self):
        self.assertEqual(self.w("\u65e5\u672c"), 4)

    def test_general_punctuation_is_one(self):
        self.assertEqual(self.w("\u2014\u201c\u201d"), 3)

    def test_counts_hashtags_and_urls(self):
        c = X.count("go https://a.co/x #one #two")
        self.assertEqual((c["urls"], c["hashtags"]), (1, 2))


class Cli(unittest.TestCase):
    def tmp(self, text):
        fd, p = tempfile.mkstemp(suffix=".txt")
        with os.fdopen(fd, "w", encoding="utf-8") as fh:
            fh.write(text)
        self.addCleanup(os.remove, p)
        return p

    def test_thread_flags_over_limit_and_exits_1(self):
        p = self.tmp("short post\n---\n" + "x" * 300 + "\n")
        code, out, _ = run("skills/x-post/xcount.py", p)
        self.assertEqual(code, 1)
        self.assertIn("OVER by 20", out)
        self.assertIn("2 posts", out)

    def test_ok_post_exits_0(self):
        code, out, _ = run("skills/x-post/xcount.py", self.tmp("fine post\n"))
        self.assertEqual(code, 0)

    def test_warns_link_in_post_one_and_hashtags(self):
        code, out, _ = run("skills/x-post/xcount.py", self.tmp("read https://a.co/x #a #b\n"))
        self.assertIn("link in post 1", out)
        self.assertIn("2 hashtags", out)

    def test_premium_limit_and_fold(self):
        code, out, _ = run("skills/x-post/xcount.py", self.tmp("word " * 100), "--premium")
        self.assertEqual(code, 0)
        self.assertIn("Show more", out)


if __name__ == "__main__":
    unittest.main()
