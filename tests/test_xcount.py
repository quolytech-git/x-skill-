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


class Split(unittest.TestCase):
    LONG = ("Para one sentence. " * 8 + "\n\n" + "Second para keeps going here. " * 14
            + "\n\nSee https://example.com/" + "x" * 300 + " for more.\n\n" + "W" * 600)

    def words(self, posts):
        import re
        return "".join(re.sub(r"\s+|\d+/\d+$", "", p) for p in posts)

    def test_every_post_fits(self):
        for limit in (280, 140):
            for p in X.split_thread(self.LONG, limit):
                self.assertLessEqual(X.weigh(p), limit)

    def test_no_text_lost_or_reordered(self):
        import re
        posts = X.split_thread(self.LONG)
        self.assertEqual("".join(re.sub(r"\s+", "", p) for p in posts),
                         re.sub(r"\s+", "", self.LONG))

    def test_url_is_never_cut(self):
        url = "https://example.com/" + "x" * 300
        self.assertTrue(any(url in p for p in X.split_thread(self.LONG)))

    def test_short_paragraphs_stay_together(self):
        posts = X.split_thread("one.\n\ntwo.\n\nthree.")
        self.assertEqual(posts, ["one.\n\ntwo.\n\nthree."])

    def test_cuts_at_sentence_not_mid_sentence(self):
        text = ("This is sentence number one of many. " * 12).strip()
        for p in X.split_thread(text):
            self.assertTrue(p.endswith("."), p[-20:])

    def test_numbering_fits_and_counts(self):
        posts = X.split_thread(self.LONG, number=True)
        n = len(posts)
        for i, p in enumerate(posts, 1):
            self.assertTrue(p.endswith(f"{i}/{n}"))
            self.assertLessEqual(X.weigh(p), 280)

    def test_long_list_keeps_its_line_breaks(self):
        lines = [f"Company {i}: example{i}.com/news/some-long-path" for i in range(12)]
        posts = X.split_thread("\n".join(lines))
        self.assertGreater(len(posts), 1)
        for p in posts:
            self.assertLessEqual(X.weigh(p), 280)
            for line in p.split("\n"):
                self.assertIn(line, lines)       # every line intact, none glued together

    def test_random_text_always_fits_and_loses_nothing(self):
        import random, re
        rng = random.Random(42)
        vocab = ["ship", "it", "today.", "https://example.com/" + "p" * 40, "\U0001F680",
                 "\U0001F468\u200d\U0001F469\u200d\U0001F467", "\u65e5\u672c\u8a9e", "x" * 300,
                 "end!", "why?", "\n", "\n\n", "$2.2B", "@handle", "#tag"]
        for _ in range(40):
            text = " ".join(rng.choice(vocab) for _ in range(rng.randint(1, 400)))
            for number in (False, True):
                posts = X.split_thread(text, number=number)
                for p in posts:
                    self.assertLessEqual(X.weigh(p), 280)
                strip = lambda s: re.sub(r"\s+", "", s)  # noqa: E731
                joined = "".join(re.sub(r"\d+/\d+$", "", p.strip()) for p in posts) if number \
                    else "".join(posts)
                self.assertEqual(strip(joined), strip(text))

    def test_splitting_work_is_linear(self):
        # Count characters weighed instead of timing, so the test cannot be
        # flaky on a slow machine. Recounting the post after every added word
        # (the old behaviour) weighs each character thousands of times.
        text = ("word " * 60 + ". ") * 400 + "word " * 20000
        weighed = [0]
        real = X.count

        def counting(t):
            weighed[0] += len(t)
            return real(t)

        X.count = counting
        try:
            posts = X.split_thread(text)
        finally:
            X.count = real
        self.assertLess(weighed[0], 10 * len(text))
        self.assertTrue(all(X.weigh(p) <= 280 for p in posts))

    def test_numbering_past_99_posts_still_fits(self):
        text = " ".join(("x" * 272 + ".") for _ in range(120))   # 273: fills a 99/99 budget exactly
        posts = X.split_thread(text, number=True)
        self.assertGreaterEqual(len(posts), 100)
        for p in posts:
            self.assertLessEqual(X.weigh(p), 280, p[-12:])

    def test_existing_breaks_are_kept(self):
        posts = X.split_thread("keep me alone\n---\nand me")
        self.assertEqual(posts, ["keep me alone", "and me"])

    def test_cli_split_stdout_is_clean_thread(self):
        code, out, err = run("skills/x-post/xcount.py", "-", "--split", stdin=self.LONG)
        self.assertEqual(code, 0)
        self.assertIn("\n---\n", out)
        self.assertNotIn("THREAD", out)       # report goes to stderr
        self.assertIn("THREAD", err)


if __name__ == "__main__":
    unittest.main()
