"""measure.py --show's commits: how many of the lookback's commits changed each function's lines, on small repos
whose histories are written so that every count is known, and held to git log -L, the command it stands for.

The Steps repo's app.py starts with alpha, beta and gamma, four lines each, and changes once a day: alpha's body;
three lines put above them all; beta's body; alpha's and gamma's at once; delta added at the end, then changed; a
line removed inside gamma; the blank line between beta and gamma removed; the file renamed, and beta changed under
its new name. At HEAD, core/app.py holds alpha at lines 4-7, beta 9-12, gamma 13-15 and delta 17-20.
"""

import json
import os
import re
import unittest

try:
    from . import support
except ImportError:
    import support

BODY = ["x = 1", "x += 1", "return x"]


def source(*parts):
    """A file's text from its parts: a list of lines as they are, or a function as (name, its body's lines)."""
    lines = []
    for part in parts:
        lines += ["def %s():" % part[0]] + ["    " + line for line in part[1]] if isinstance(part, tuple) else part
    return "".join(line + "\n" for line in lines)


def listing(out, path):
    """--show's listing of a file: its lines between its first and its table, and per function its first-last and
    its commits, None where the table has no such column."""
    block = out.split("\n%s: " % path, 1)[1].split("\n\n", 1)[0].split("\n")
    at = next(k for k, line in enumerate(block) if line.split()[:1] == ["first-last"])
    counted = block[at].split()[4:5] == ["commits"]
    rows = [row.split() for row in block[at + 1:]]
    return block[1:at], dict((p[-1], (p[0], p[4] if counted else None)) for p in rows)


def build_steps():
    repo, marks = support.Repo("steps"), {}
    alpha, beta, gamma, delta = list(BODY), list(BODY), list(BODY), list(BODY)
    top, parts = [], {"delta": False, "blank": True}

    def text():
        return source(top, ("alpha", alpha), [""], ("beta", beta), [""] if parts["blank"] else [], ("gamma", gamma),
                      [""] + source(("delta", delta)).splitlines() if parts["delta"] else [])

    marks[1] = repo.commit("2026-01-01", "Start", {"app.py": text()})
    alpha[1] = "x += 2"
    marks[2] = repo.commit("2026-01-02", "Change alpha", {"app.py": text()})
    top[:] = ["import os", "import re", ""]
    marks[3] = repo.commit("2026-01-03", "Put lines above", {"app.py": text()})
    beta[1] = "x += 3"
    marks[4] = repo.commit("2026-01-04", "Change beta", {"app.py": text()})
    alpha[2], gamma[0] = "return x * 2", "x = 4"
    marks[5] = repo.commit("2026-01-05", "Change alpha and gamma", {"app.py": text()})
    parts["delta"] = True
    marks[6] = repo.commit("2026-01-06", "Add delta", {"app.py": text()})
    delta[1] = "x += 5"
    marks[7] = repo.commit("2026-01-07", "Change delta", {"app.py": text()})
    del gamma[1]
    marks[8] = repo.commit("2026-01-08", "Remove a line in gamma", {"app.py": text()})
    parts["blank"] = False
    marks[9] = repo.commit("2026-01-09", "Remove the blank line after beta", {"app.py": text()})
    marks[10] = repo.commit("2026-01-10", "Move it", rename={"app.py": "core/app.py"})
    beta[0] = "x = 6"
    marks[11] = repo.commit("2026-01-11", "Change beta again", {"core/app.py": text()})
    repo.done()
    return repo, marks


# Python code run with the scripts' folder first on its path: each span's commits, as History.changed gives them,
# of a file of a repo, as JSON.
CHANGED = """
import json, os, sys
sys.path.insert(0, os.environ["REFACTOR_PASS_SCRIPTS"])
import measure
repo, path = sys.argv[1:3]
text = open(os.path.join(repo, path), "rb").read().decode("utf-8", "replace")
found = measure.functions(path, text, [])[1]
history = measure.History(repo, repo, measure.LOOKBACK, [], [])
spans, changed = history.changed(path, text, found, True)[:2]
print(json.dumps([[f[0], sorted(shas)] for f, shas in zip(found, changed)]))
"""


def changed_and_logged(repo, path):
    """Per function of the file: its name, the commits History.changed says changed it, and those git log -L
    FIRST,LAST:FILE lists, merges aside, for its lines as --show gives them."""
    result = support.run_python(CHANGED, repo, path)
    assert result.code == 0, result
    rows = []
    shown = listing(support.run("measure.py", "-C", repo, "--show", path).out, path)[1]
    for (name, shas), (span, _) in zip(json.loads(result.out), shown.values()):
        first, last = span.split("-")
        logged = support.git(repo, "log", "-L%s,%s:%s" % (first, last, path), "--format=%x01%H %P", "HEAD")
        rows.append((name, shas, sorted(entry[1:].split()[0] for entry in logged.split("\n")
                                        if entry.startswith("\x01") and len(entry.split()) <= 2)))
    return rows


class Steps(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.repo, cls.marks = build_steps()
        cls.result = support.run("measure.py", "-C", cls.repo.path, "--show", "core/app.py")
        cls.said, cls.rows = listing(cls.result.out, "core/app.py")

    def test_each_functions_commits(self):
        # alpha: the start, its change and the change with gamma, not the lines put above it; beta: the start and
        # its two changes, the second under the new name; gamma: the start, the change with alpha and the line
        # removed inside it, not the blank line removed above it; delta: the commit that added it and its change.
        self.assertEqual((self.result.code, self.result.err), (0, ""), self.result)
        self.assertEqual(self.rows, {"alpha": ("4-7", "3"), "beta": ("9-12", "3"), "gamma": ("13-15", "3"),
                                     "delta": ("17-20", "2")})
        self.assertRegex(self.result.out, r"(?m)^first-last\s+lines\s+deepest\s+band\s+commits\s+function$")

    def test_what_the_count_is_said(self):
        first, last, moved = [self.repo.short(self.marks[n]) for n in (1, 11, 10)]
        self.assertEqual(self.said, [
            "Commits: of the repo's 11 commits, its whole history, fewer than the 1000 asked, %s (2026-01-11) back "
            "to %s (2026-01-01), those that changed each function's lines, followed back as git log -L "
            "FIRST,LAST:FILE follows them; 11 of them changed this file." % (last, first),
            "It was added in %s (2026-01-01), inside the lookback, so its counts start there. It's followed back "
            "through its rename from app.py in %s (2026-01-10)." % (first, moved)])

    def test_the_lookback(self):
        # The last 5 commits (7 to 11): delta's change, gamma's line removed and beta's last change; the file was
        # added before them.
        result = support.run("measure.py", "-C", self.repo.path, "--show", "core/app.py", "--lookback", "5")
        said, rows = listing(result.out, "core/app.py")
        self.assertEqual([rows[n][1] for n in ("alpha", "beta", "gamma", "delta")], ["0", "1", "1", "1"])
        self.assertTrue(said[0].startswith("Commits: of the repo's last 5 commits, %s (2026-01-11) back to %s "
                                           "(2026-01-07), those" % (self.repo.short(self.marks[11]),
                                                                    self.repo.short(self.marks[7]))), said)
        self.assertTrue(said[0].endswith("; 5 of them changed this file."), said)
        self.assertEqual(said[1], "It's followed back through its rename from app.py in %s (2026-01-10)."
                         % self.repo.short(self.marks[10]))
        # From the 6th commit: delta was added inside the lookback, and counts the commit that added it.
        rows = listing(support.run("measure.py", "-C", self.repo.path, "--show", "core/app.py", "--lookback", "6"
                                   ).out, "core/app.py")[1]
        self.assertEqual([rows[n][1] for n in ("alpha", "beta", "gamma", "delta")], ["0", "1", "1", "2"])

    def test_held_to_git_log_l(self):
        rows = changed_and_logged(self.repo.path, "core/app.py")
        self.assertEqual([name for name, _, _ in rows], ["alpha", "beta", "gamma", "delta"])
        for name, ours, logged in rows:
            with self.subTest(function=name):
                self.assertEqual(ours, logged)
        sha = self.repo.sha
        self.assertEqual(rows[0][1], sorted(sha(self.marks[n]) for n in (1, 2, 5)))

    def test_a_shallow_clone(self):
        # Its history stops at the 9th commit, which looks as if it adds every file: left out, as the heatmap does.
        clone = os.path.join(support.new_folder("shallow"), "steps")
        uri = "file://" + ("/" if support.WINDOWS else "") + self.repo.path.replace("\\", "/")
        support.git(support.temp_root(), "clone", "-q", "--depth", "3", uri, clone)
        said, rows = listing(support.run("measure.py", "-C", clone, "--show", "core/app.py").out, "core/app.py")
        self.assertEqual([rows[n][1] for n in ("alpha", "beta", "gamma", "delta")], ["0", "1", "0", "0"])
        self.assertTrue(said[0].startswith("Commits: of the 2 commits this shallow clone holds, fewer than the 1000 "
                                           "asked, %s (2026-01-11) back to %s (2026-01-10), " % (
                                               self.repo.short(self.marks[11]), self.repo.short(self.marks[10]))), said)
        self.assertTrue(said[0].endswith("; 2 of them changed this file. This is a shallow clone, so its history "
                                         "stops at %s (2026-01-09): `git fetch --unshallow` fetches the rest."
                                         % self.repo.short(self.marks[9])), said)
        once = os.path.join(support.new_folder("shallow1"), "steps")
        support.git(support.temp_root(), "clone", "-q", "--depth", "1", uri, once)
        said, rows = listing(support.run("measure.py", "-C", once, "--show", "core/app.py").out, "core/app.py")
        self.assertEqual(said, ["Commits: none, as the lookback holds no commit but where this shallow clone's history "
                                "stops, which looks as if it adds every file: `git fetch --unshallow` fetches the "
                                "rest."])
        self.assertEqual(rows["beta"], ("9-12", None))

    def test_no_setting_or_variable_changes_them(self):
        # A user's diff settings that would move hunks, cut a file's tail or name paths otherwise, and git's
        # variables pointing at another repo.
        home = support.new_folder("home")
        config = support.write_text(os.path.join(home, "gitconfig"), "".join(
            "[%s]\n\t%s\n" % tuple(s.split(" ", 1)) for s in (
                "diff algorithm = patience", "diff indentHeuristic = true", "diff context = 0", "diff renames = false",
                "diff interHunkContext = 20", "diff noprefix = true", "diff mnemonicPrefix = true",
                "diff external = git hash-object", "diff relative = true", "diff renameLimit = 1",
                "log showSignature = true", "log follow = true", "log showRoot = false", "color ui = always",
                "core quotePath = false", "core bigFileThreshold = 1", "i18n logOutputEncoding = ISO-8859-1",
                "format pretty = oneline", "notes displayRef = refs/notes/*")))
        other = support.Repo("other")
        other.commit("2026-02-01", "Elsewhere", {"z.py": "x = 1\n"})
        other.done()
        hostile = support.run("measure.py", "-C", self.repo.path, "--show", "core/app.py", env={
            "GIT_CONFIG_GLOBAL": config, "GIT_DIR": os.path.join(other.path, ".git"), "GIT_WORK_TREE": other.path,
            "GIT_EXTERNAL_DIFF": "git hash-object"})
        self.assertEqual((hostile.code, hostile.out, hostile.err), (0, self.result.out, ""))


class Branches(unittest.TestCase):
    """A merge: f changed before the fork and again in the merge itself; g on both branches, the merge keeping the
    side branch's; and h changed the same way on both. A merge counts for nothing, as the heatmap skips merges; a
    function's lines are followed into the first parent that has them as the merge does, as git log -L follows
    them, so g counts the side branch's change and not main's, and h main's alone; and f's change before the fork,
    reached by both sides, counts once."""

    @classmethod
    def setUpClass(cls):
        repo, marks = support.Repo("branches"), {}
        f, g, h = list(BODY), list(BODY), list(BODY)

        def text():
            return source(("f", f), [""], ("g", g), [""], ("h", h))

        marks[1] = repo.commit("2026-01-01", "Start", {"app.py": text()})
        f[1] = "x += 2"
        marks[2] = repo.commit("2026-01-02", "Change f", {"app.py": text()})
        g[1], h[1] = "x += 3", "x += 4"
        marks["side"] = repo.commit("2026-01-03", "Change g and h on the side", {"app.py": text()}, branch="side",
                                    parent=marks[2])
        g[:2] = ["x = 9", "x += 1"]
        marks[3] = repo.commit("2026-01-04", "Change g and h", {"app.py": text()})
        g[:2], f[2] = ["x = 1", "x += 3"], "return x - 1"
        marks["merge"] = repo.commit("2026-01-05", "Merge the side", {"app.py": text()}, merge=marks["side"])
        g[0] = "x = 5"
        marks[4] = repo.commit("2026-01-06", "Change g", {"app.py": text()})
        repo.done()
        cls.repo, cls.marks = repo, marks

    def test_counts(self):
        result = support.run("measure.py", "-C", self.repo.path, "--show", "app.py")
        said, rows = listing(result.out, "app.py")
        self.assertEqual(rows, {"f": ("1-4", "2"), "g": ("6-9", "3"), "h": ("11-14", "2")})
        self.assertIn("of the repo's 5 commits, its whole history,", said[0])  # The merge isn't one of them.
        # The last 3 commits that aren't merges: g's last change, h's and the side branch's, the merge passed through.
        rows = listing(support.run("measure.py", "-C", self.repo.path, "--show", "app.py", "--lookback", "3").out,
                       "app.py")[1]
        self.assertEqual(rows, {"f": ("1-4", "0"), "g": ("6-9", "2"), "h": ("11-14", "1")})

    def test_held_to_git_log_l_but_for_the_merge(self):
        rows = changed_and_logged(self.repo.path, "app.py")
        for name, ours, logged in rows:
            with self.subTest(function=name):
                self.assertEqual(ours, logged)
        self.assertEqual([shas for _, shas, _ in rows[1:]], [sorted(self.repo.sha(self.marks[n]) for n in commits)
                                                             for commits in ((1, "side", 4), (1, 3))])
        # git log -L lists the merge for f, whose lines it changed; --show counts no merge.
        logged = support.git(self.repo.path, "log", "-L1,4:app.py", "--format=%x01%H", "HEAD")
        self.assertIn("\x01" + self.repo.sha(self.marks["merge"]), logged)


class LeftOut(unittest.TestCase):
    """A reformat listed in .git-blame-ignore-revs, which also puts a line above everything; a housekeeping bot's
    commit, a translation bot's, and one --exclude-commits names: none counts, but each moves the lines."""

    @classmethod
    def setUpClass(cls):
        repo, marks = support.Repo("left-out"), {}
        f, g, top = list(BODY), list(BODY), []

        def text():
            return source(top, ("f", f), [""], ("g", g))

        marks[1] = repo.commit("2026-01-01", "Start", {"app.py": text()})
        top, f, g = ['"""The app."""'], [line.replace(" ", "  ") for line in f], [line.replace(" ", "  ") for line in g]
        marks[2] = repo.commit("2026-01-02", "Reformat", {"app.py": text()})
        repo.done()
        marks[3] = repo.commit("2026-01-03", "Ignore the reformat", {".git-blame-ignore-revs": "# Reformat\n%s\n"
                                                                     % repo.sha(marks[2])})
        g[1] = "x  +=  9"
        marks[4] = repo.commit("2026-01-04", "Bump", {"app.py": text()},
                               author="dependabot[bot] <49699333+dependabot[bot]@users.noreply.github.com>")
        f[1] = "x  +=  8"
        marks[5] = repo.commit("2026-01-05", "Translate f", {"app.py": text()}, author="Weblate <noreply@weblate.org>")
        g[0] = "x  =  7"
        marks[6] = repo.commit("2026-01-06", "Change g", {"app.py": text()})
        f[0] = "x  =  6"
        marks[7] = repo.commit("2026-01-07", "Change f", {"app.py": text()})
        repo.done()
        cls.repo, cls.marks = repo, marks

    def test_left_out_as_the_heatmap_leaves_them_out(self):
        said, rows = listing(support.run("measure.py", "-C", self.repo.path, "--show", "app.py").out, "app.py")
        self.assertEqual(rows, {"f": ("2-5", "3"), "g": ("7-10", "2")})  # f: 1, 5, 7; g: 1, 6.
        self.assertEqual(said[2], "Left out of the counts, as the heatmap leaves them out, though their changes "
                                  "still move the lines: of this file's commits, 1 in .git-blame-ignore-revs, 1 by "
                                  "housekeeping bots (dependabot[bot] 1).")

    def test_bot_and_exclude_commits(self):
        result = support.run("measure.py", "-C", self.repo.path, "--show", "app.py", "--bot", "weblate",
                             "--exclude-commits", self.repo.short(self.marks[6]).upper())
        said, rows = listing(result.out, "app.py")
        self.assertEqual(rows, {"f": ("2-5", "2"), "g": ("7-10", "1")})
        self.assertEqual(said[2].split(": ", 1)[1], "of this file's commits, 1 asked, 1 in .git-blame-ignore-revs, 2 "
                                                    "by housekeeping bots (Weblate 1, dependabot[bot] 1).")
        self.assertTrue(said[0].endswith("; 2 of them changed this file."), said)

    def test_options_that_go_with_show(self):
        for args, message in ((["--lookback", "5"], "--lookback goes with --show: --show FILE --lookback N"),
                              (["--bot", "x"], "--bot goes with --show: --show FILE --bot NAME"),
                              (["--exclude-commits", "HEAD"], "--exclude-commits goes with --show"),
                              (["--show", "app.py", "--lookback", "0"], "argument --lookback: must be 1 or more"),
                              (["--show", "app.py", "--bot", " "], "a bot's name can't be blank")):
            with self.subTest(args=args):
                result = support.run("measure.py", "-C", self.repo.path, *args)
                self.assertEqual((result.code, result.out), (2, ""), result)
                self.assertIn(message, result.err)
        result = support.run("measure.py", "-C", self.repo.path, "--show", "app.py", "--exclude-commits", "zzz")
        self.assertEqual((result.code, result.out), (1, ""), result)
        self.assertEqual(result.err, "measure.py: --exclude-commits zzz isn't a commit here: give a commit's hash, a "
                                     "tag or a branch.\n")


class WorkingTree(unittest.TestCase):
    """The working tree's file differs from HEAD's: two lines put above, a function put between and alpha's body
    changed. Its lines are followed back to HEAD's; and files no commit has, and a repo with none."""

    @classmethod
    def setUpClass(cls):
        repo = support.Repo("edited")
        cls.start = repo.commit("2026-01-01", "Start", {"app.py": source(("alpha", BODY), [""], ("beta", BODY))})
        repo.commit("2026-01-02", "Change beta", {"app.py": source(("alpha", BODY), [""], ("beta", ["x = 2"]))})
        repo.done()
        repo.write("app.py", source(["import os", ""], ("alpha", ["x = 3"] + BODY[1:]), [""],
                                    ("fresh", ["y = 0", "return y"]), [""], ("beta", ["x = 2"])))
        repo.write("loose.py", source(("loose", BODY)))
        repo.write("staged.py", source(("staged", BODY)))
        support.git(repo.path, "add", "staged.py")
        cls.repo = repo
        cls.result = support.run("measure.py", "-C", repo.path, "--show", "app.py", "--show", "loose.py", "--show",
                                 "staged.py")

    def test_followed_back_to_heads_lines(self):
        said, rows = listing(self.result.out, "app.py")
        self.assertEqual(rows, {"alpha": ("3-6", "1"), "fresh": ("8-10", "new"), "beta": ("12-13", "2")})
        self.assertEqual(said[-1], "The working tree changes this file: each function is followed back to HEAD's "
                                   "lines through that change, which counts for none, and new marks one only the "
                                   "working tree has; git log -L reads HEAD's lines.")

    def test_files_no_commit_has(self):
        self.assertEqual(listing(self.result.out, "loose.py"), (["Commits: none, as git doesn't track it."],
                                                                {"loose": ("1-4", None)}))
        self.assertEqual(listing(self.result.out, "staged.py"), (["Commits: none, as git tracks it, but no commit "
                                                                  "has it yet."], {"staged": ("1-4", None)}))
        self.assertRegex(self.result.out, r"(?m)^first-last\s+lines\s+deepest\s+band\s+function$")

    def test_a_repo_with_no_commits(self):
        repo = support.Repo("fresh")
        repo.write("a.py", source(("a", BODY)))
        support.git(repo.path, "add", "a.py")
        result = support.run("measure.py", "-C", repo.path, "--show", "a.py")
        self.assertEqual(result.code, 0, result)
        self.assertEqual(listing(result.out, "a.py"), (["Commits: none, as the repo has no commits yet."],
                                                       {"a": ("1-4", None)}))

    def test_line_ends_alone_change_nothing(self):
        # The working tree's file with CRLF line ends where HEAD's has LF: no change to follow back through.
        repo = support.Repo("ends")
        repo.commit("2026-01-01", "Start", {"app.py": source(("alpha", BODY))})
        repo.done()
        repo.write("app.py", source(("alpha", BODY)).replace("\n", "\r\n"))
        said, rows = listing(support.run("measure.py", "-C", repo.path, "--show", "app.py").out, "app.py")
        self.assertEqual((len(said), rows), (2, {"alpha": ("1-4", "1")}))


class Kinds(unittest.TestCase):
    """A nested function, a file of CRLF line ends, JavaScript and Ruby, and a name with a space and a letter past
    ASCII, which git's diff quotes."""

    @classmethod
    def setUpClass(cls):
        repo = support.Repo("kinds")
        nested = ["def outer():", "    x = 1", "    def inner():", "        return 2", "    return inner"]
        js = ["function a() {", "  return 1;", "}", "", "function b() {", "  return 2;", "}"]
        rb = ["def a", "  1", "end", "", "def b", "  2", "end"]
        odd = "src/na" + chr(0xEF) + "ve file.py"
        slide = ["def a():", "    x = 1", "", "    if x:", "def g():", "        x = 2"]
        tricky = ["def f():", "    x = 1", "-- a/x"]
        ends = ["def f():"] + ["    " + line for line in BODY] + ["", "def g():", "    x = 1"]
        algo = ["def a():", "    x = 1", "    if x:", "def g():", "        x = 2"]

        def files():
            return {"nested.py": "".join(line + "\n" for line in nested),
                    "crlf.py": source(("f", BODY), [""], ("g", ["return 1"])).replace("\n", "\r\n"),
                    "app.js": "".join(line + "\n" for line in js), "app.rb": "".join(line + "\n" for line in rb),
                    odd: source(("f", BODY), [""], ("g", ["return 1"])),
                    "slide.py": "".join(line + "\n" for line in slide), "tricky.py": "\n".join(tricky),
                    "ends.py": "".join(line + "\n" for line in ends), "algo.py": "".join(line + "\n" for line in algo)}

        repo.commit("2026-01-01", "Start", files())
        nested[3], js[5], rb[1] = "        return 3", "  return 3;", "  4"
        slide[4:4], tricky[1:] = ["def f():", "    if x:"], ["    x = 2", "++ b/y"]
        ends[3], algo[2:] = "    return x + 1", ["        x = 2", "        x = 2", "def g():"]
        repo.commit("2026-01-02", "Change inner, b in JavaScript and a in Ruby", files())
        nested[1], js[:0], rb[:0] = "    x = 2", ["'use strict';", ""], ["# A comment.", ""]
        ends[2:4] = ["    x += 2", "    return x + 2"]
        repo.commit("2026-01-03", "Change outer, put lines above", files())
        changed = files()
        changed["crlf.py"] = changed["crlf.py"].replace("x += 1", "x += 2")
        changed[odd] = changed[odd].replace("x += 1", "x += 2")
        repo.commit("2026-01-04", "Change f", changed)
        repo.done()
        cls.result = support.run("measure.py", "-C", repo.path, *[a for p in sorted(files()) for a in ("--show", p)])
        cls.odd, cls.path = odd, repo.path

    def test_a_change_inside_a_nested_function_counts_for_both(self):
        self.assertEqual(listing(self.result.out, "nested.py")[1], {"outer": ("1-5", "3"), "inner": ("3-4", "2")})

    def test_crlf_line_ends(self):
        self.assertEqual(listing(self.result.out, "crlf.py")[1], {"f": ("1-4", "2"), "g": ("6-7", "1")})

    def test_javascript_and_ruby(self):
        self.assertEqual(listing(self.result.out, "app.js")[1], {"a": ("3-5", "1"), "b": ("7-9", "2")})
        self.assertEqual(listing(self.result.out, "app.rb")[1], {"a": ("3-5", "2"), "b": ("7-9", "1")})

    def test_a_name_git_quotes(self):
        self.assertEqual(listing(self.result.out, self.odd)[1], {"f": ("1-4", "2"), "g": ("6-7", "1")})

    def test_lines_added_where_git_log_l_puts_them(self):
        # f's two lines fit below a's last line or from it, which repeats f's last: git log -L's diff, which has no
        # indent heuristic, puts them below, so a's commits don't count the one that added f.
        self.assertEqual(listing(self.result.out, "slide.py")[1], {"a": ("1-4", "1"), "f": ("5-6", "1"),
                                                                   "g": ("7-8", "1")})
        self.assertEqual(re.findall("\x01(.*)", support.git(self.path, "log", "-L1,4:slide.py", "--format=%x01%s")),
                         ["Start"])

    def test_lines_of_a_change_that_read_as_its_headers(self):
        # Lines removed and added that read -- a/x and ++ b/y, the first and last with no newline at their end.
        self.assertEqual(listing(self.result.out, "tricky.py")[1], {"f": ("1-2", "2")})

    def test_a_change_that_takes_in_lines_on_either_side(self):
        # f's last two lines changed at once: followed back, f's lines take in the whole of that change, so the
        # change before it to f's last line counts.
        self.assertEqual(listing(self.result.out, "ends.py")[1], {"f": ("1-4", "3"), "g": ("6-7", "1")})

    def test_by_git_log_ls_diff(self):
        # Myers' diff, which git log -L takes whatever the config says, has g's line added in the second commit,
        # where a patience diff has it moved from the first: the same count, of another commit.
        self.assertEqual(listing(self.result.out, "algo.py")[1], {"a": ("1-4", "2"), "g": ("5-5", "1")})
        rows = changed_and_logged(self.path, "algo.py")
        self.assertEqual([ours for _, ours, _ in rows], [logged for _, _, logged in rows])
        self.assertEqual(re.findall("\x01(.*)", support.git(self.path, "log", "-L5,5:algo.py", "--format=%x01%s")),
                         ["Change inner, b in JavaScript and a in Ruby"])


class Split(unittest.TestCase):
    """A file copied to a new name and its old name deleted, on main, while a side branch changed g under the old
    name, and the side branch merged: no commit renames it, but the merge's change from the side branch does, and
    g is followed there, as git log -L follows it."""

    def test_renamed_across_a_merge(self):
        repo, marks = support.Repo("split"), {}
        start = source(("f", BODY), [""], ("g", BODY))
        changed = source(("f", BODY), [""], ("g", ["x = 2"] + BODY[1:]))
        marks[1] = repo.commit("2026-01-01", "Start", {"a.py": start})
        marks["side"] = repo.commit("2026-01-02", "Change g", {"a.py": changed}, branch="side", parent=marks[1])
        marks[2] = repo.commit("2026-01-03", "Copy a.py to b.py", {"b.py": start})
        marks[3] = repo.commit("2026-01-04", "Remove a.py", delete=["a.py"])
        repo.commit("2026-01-05", "Merge the side", {"b.py": changed}, merge=marks["side"])
        repo.done()
        self.assertEqual(listing(support.run("measure.py", "-C", repo.path, "--show", "b.py").out, "b.py")[1],
                         {"f": ("1-4", "1"), "g": ("6-9", "2")})
        rows = changed_and_logged(repo.path, "b.py")
        self.assertEqual([(ours, logged) for _, ours, logged in rows], [
            ([repo.sha(marks[2])], [repo.sha(marks[2])]),
            (sorted(repo.sha(marks[n]) for n in (1, "side")),) * 2])

    @unittest.expectedFailure
    def test_a_file_copied_to_two_names_and_deleted(self):
        # Known limit, which the help names: renames found as the heatmap finds them pair x.py with z.py, its exact
        # copy, where git log -L, following f.py alone, pairs x.py with it.
        repo = support.Repo("copied")
        start = source(*[("f%d" % k, ["return %d" % k]) for k in range(1, 11)])
        repo.commit("2026-01-01", "Start", {"x.py": start})
        repo.commit("2026-01-02", "Copy x.py twice", {"z.py": start,
                                                      "f.py": start.replace("return 1\n", "return 10\n")},
                    delete=["x.py"])
        repo.commit("2026-01-03", "Change f9", {"f.py": start.replace("return 9\n", "return 90\n")})
        repo.done()
        rows = changed_and_logged(repo.path, "f.py")
        self.assertEqual(rows[8][1], rows[8][2])

    def test_lines_that_reach_a_commit_under_two_names(self):
        # a.py copied to b.py and changed; one branch moves a.py to x.py, the other b.py; the merge changes it
        # otherwise than both. Each function's lines reach the copy's commit as a.py and as b.py, and it counts
        # once, as git log -L lists it.
        repo, marks = support.Repo("two-names"), {}
        start = source(("f", BODY), [""], ("g", BODY))
        marks[1] = repo.commit("2026-01-01", "Start", {"a.py": start})
        marks[2] = repo.commit("2026-01-02", "Copy a.py, change it", {"b.py": start,
                                                                       "a.py": start.replace("1\n", "2\n")})
        side = repo.commit("2026-01-03", "Move a.py", rename={"a.py": "x.py"}, delete=["b.py"], branch="side",
                           parent=marks[2])
        repo.commit("2026-01-04", "Move b.py", rename={"b.py": "x.py"}, delete=["a.py"])
        repo.commit("2026-01-05", "Merge", {"x.py": start.replace("1\n", "3\n")}, merge=side)
        repo.done()
        said, rows = listing(support.run("measure.py", "-C", repo.path, "--show", "x.py").out, "x.py")
        self.assertEqual(rows, {"f": ("1-4", "2"), "g": ("6-9", "2")})
        for name, ours, logged in changed_and_logged(repo.path, "x.py"):
            self.assertEqual(ours, logged, name)
        # The file was added twice, as a.py and as b.py: its counts start at the older. Without the first commit,
        # its lines go on past the lookback as a.py, and it wasn't added inside it.
        self.assertTrue(said[1].startswith("It was added in %s (2026-01-01), inside" % repo.short(marks[1])), said)
        said = listing(support.run("measure.py", "-C", repo.path, "--show", "x.py", "--lookback", "3").out, "x.py")[0]
        self.assertTrue(said[1].startswith("It's followed back through its renames from "), said)


# A script run with one of measure's or scoping's functions replaced, as a bug or a slow git would have it.
REPLACED = """
import os, subprocess, sys
sys.path.insert(0, os.environ["REFACTOR_PASS_SCRIPTS"])
import measure, scoping
%s
sys.argv = ["measure.py"] + sys.argv[1:]
scoping.guard(measure.main)
"""


class Limits(unittest.TestCase):
    """Reading the lookback cut short after a time, changes that take too long to read, and a bug in the counting:
    the listing comes out each time, and says so."""

    @classmethod
    def setUpClass(cls):
        cls.repo, cls.marks = build_steps()

    def run_with(self, change, *args):
        result = support.run_python(REPLACED % change, "-C", self.repo.path, "--show", "core/app.py", *args)
        self.assertEqual((result.code, result.err), (0, ""), result)
        return listing(result.out, "core/app.py")

    def test_a_lookback_cut_short(self):
        # A clock that moves 10 seconds each time it's read: 3 commits are read in 35 seconds.
        said, rows = self.run_with("ticks = iter(range(0, 10 ** 6, 10))\nmeasure.time = type('T', (), {'time': "
                                   "staticmethod(lambda: next(ticks))})\nmeasure.LOOKBACK_SECONDS = 35")
        self.assertTrue(said[0].startswith("Commits: of the repo's last 3 commits, as many of the 1000 asked as could "
                                           "be read in 35 seconds, %s (2026-01-11) back to %s (2026-01-09), " % (
                                               self.repo.short(self.marks[11]), self.repo.short(self.marks[9]))), said)
        self.assertEqual(rows["beta"], ("9-12", "1"))
        said, rows = self.run_with("measure.LOOKBACK_SECONDS = -1")
        self.assertEqual(said, ["Commits: none, as no commit could be read in -1 seconds."])

    def test_git_that_says_nothing(self):
        # A git log that writes nothing is stopped at the limit, though no commit's hash comes to look at the time.
        said, rows = self.run_with(
            "import types\nreal = subprocess.Popen\ndef silent(args, **options):\n    return real([sys.executable, "
            "'-c', 'import time; time.sleep(120)'], **options)\nmeasure.subprocess = types.SimpleNamespace(Popen="
            "silent, PIPE=subprocess.PIPE, DEVNULL=subprocess.DEVNULL, TimeoutExpired=subprocess.TimeoutExpired)\n"
            "measure.LOOKBACK_SECONDS = 2")
        self.assertEqual(said, ["Commits: none, as no commit could be read in 2 seconds."])

    def test_changes_that_take_too_long(self):
        said, rows = self.run_with(
            "real = scoping.git\ndef slow(repo, *args, **options):\n    if 'diff-tree' in args:\n        raise "
            "subprocess.TimeoutExpired(args, options['timeout'])\n    return real(repo, *args, **options)\n"
            "scoping.git = slow")
        self.assertEqual(said, ["Commits: none, as reading this file's changes in the lookback took over 30 seconds; "
                                "a smaller --lookback reads fewer."])
        self.assertEqual(rows["alpha"], ("4-7", None))

    def test_a_planted_failure_is_survived(self):
        said, rows = self.run_with("def broken(*args):\n    raise IndexError('planted')\nmeasure.followed = broken")
        self.assertEqual(said, ["Commits: counting them failed, so there are none. That's a bug in measure.py, and "
                                "this file would help fix it."])
        self.assertEqual(rows["delta"], ("17-20", None))

    def test_the_help_says_it(self):
        flat = " ".join(support.run("measure.py", "--help").out.split())
        for words in ("followed back as git log -L follows them", "a merge doesn't count",
                      "a change inside a nested function counts for it and for its parent",
                      "find a file's renames as the heatmap does"):
            with self.subTest(words=words):
                self.assertIn(words, flat)


if __name__ == "__main__":
    unittest.main()
