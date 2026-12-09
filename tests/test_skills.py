"""The docs are the interface. Every command a SKILL.md or the README tells
Claude to run must exist, with those exact flags; every hook it names must be
in hooks.json; every skill must be loadable."""
import glob
import json
import os
import re
import unittest

from _load import ROOT, path, run

SKILLS = sorted(glob.glob(os.path.join(ROOT, "skills", "x-*")))
CMD_RE = re.compile(r"^\s*python3 (\S+\.py)(.*?)(?:#.*)?$", re.MULTILINE)
BLOCK_RE = re.compile(r"```bash\n(.*?)```", re.DOTALL)
HOOK_REF_RE = re.compile(r"#(\d{1,2}) {1,2}([A-Z][a-z]+)")
_help_cache = {}


def read(p):
    with open(p, encoding="utf-8") as fh:
        return fh.read()


def frontmatter(text):
    m = re.match(r"---\n(.*?)\n---\n", text, re.DOTALL)
    return m.group(1) if m else None


def help_text(script, sub=None):
    key = (script, sub)
    if key not in _help_cache:
        args = ([sub] if sub else []) + ["--help"]
        code, out, err = run(os.path.relpath(script, ROOT).replace(os.sep, "/"), *args)
        _help_cache[key] = (code, out + err)
    return _help_cache[key]


def commands():
    """(doc, script path, args) for every python3 command in a bash block."""
    docs = [os.path.join(d, "SKILL.md") for d in SKILLS] + [path("README.md")]
    for doc in docs:
        base = os.path.dirname(doc)
        for block in BLOCK_RE.findall(read(doc)):
            for script, args in CMD_RE.findall(block):
                full = os.path.normpath(os.path.join(base, script))
                if not os.path.exists(full):
                    # Inside a skill, a bare name means "next to this SKILL.md".
                    full = os.path.normpath(os.path.join(base, os.path.basename(script)))
                yield doc, full, args.split()


class Skills(unittest.TestCase):
    def test_twelve_skills(self):
        self.assertEqual(len(SKILLS), 12)

    def test_frontmatter_name_matches_folder(self):
        for d in SKILLS:
            fm = frontmatter(read(os.path.join(d, "SKILL.md")))
            self.assertIsNotNone(fm, d)
            self.assertIn(f"name: {os.path.basename(d)}\n", fm + "\n", d)
            self.assertRegex(fm, r"description: >-\n\s+\S", d)

    def test_readme_lists_every_skill(self):
        readme = read(path("README.md"))
        for d in SKILLS:
            self.assertIn(f"`/{os.path.basename(d)}`", readme)

    def test_json_files_parse(self):
        for p in glob.glob(os.path.join(ROOT, "skills", "*", "*.json")) + \
                glob.glob(os.path.join(ROOT, ".claude-plugin", "*.json")):
            with self.subTest(p=p):
                json.loads(read(p))

    def test_hooks_and_rubric_shape(self):
        hooks = json.loads(read(path("skills/x-post/hooks.json")))["hooks"]
        self.assertEqual([h["id"] for h in hooks], list(range(1, 22)))
        rubric = json.loads(read(path("skills/x-profile/rubric.json")))
        self.assertEqual(sum(i["points"] for i in rubric["items"]), rubric["total"])


class DocumentedCommands(unittest.TestCase):
    def test_every_documented_script_exists(self):
        seen = 0
        for doc, script, _ in commands():
            seen += 1
            with self.subTest(doc=os.path.relpath(doc, ROOT), script=script):
                self.assertTrue(os.path.exists(script), f"{script} named in {doc} does not exist")
        self.assertGreater(seen, 20)

    def test_every_documented_flag_and_subcommand_is_real(self):
        for doc, script, args in commands():
            if not os.path.exists(script):
                continue
            code, top = help_text(script)
            self.assertEqual(code, 0, f"{script} --help failed")
            # Subcommands print as "{a,b,c} ..."; option choices do not.
            subs = re.search(r"\{([\w,]+)\} \.\.\.", top)
            sub = None
            if subs:
                choices = subs.group(1).split(",")
                positional = [a for a in args if not a.startswith("-")]
                with self.subTest(doc=os.path.relpath(doc, ROOT), cmd=" ".join(args)):
                    self.assertTrue(positional and positional[0] in choices,
                                    f"{os.path.basename(script)} needs one of {choices}: {args}")
                sub = positional[0] if positional else None
            _, text = help_text(script, sub) if sub else (0, top)
            for flag in (a for a in args if a.startswith("--")):
                with self.subTest(doc=os.path.relpath(doc, ROOT), script=os.path.basename(script), flag=flag):
                    self.assertIn(flag, text)


class HookReferences(unittest.TestCase):
    def test_hook_numbers_match_names(self):
        hooks = {h["id"]: h["name"] for h in json.loads(read(path("skills/x-post/hooks.json")))["hooks"]}
        for d in SKILLS:
            for n, word in HOOK_REF_RE.findall(read(os.path.join(d, "SKILL.md"))):
                n = int(n)
                if n > 21:
                    continue
                with self.subTest(skill=os.path.basename(d), ref=f"#{n} {word}"):
                    self.assertIn(word, re.split(r"[ -]", hooks[n]))


if __name__ == "__main__":
    unittest.main()
