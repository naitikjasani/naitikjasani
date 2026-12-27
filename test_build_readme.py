import pathlib
import tempfile
import unittest
import urllib.error
from datetime import date

import build_readme as b

README = """intro
<!-- recent_commits starts -->
old
<!-- recent_commits ends -->
outro
"""


def repo(name, **flags):
    return {"name": name, "full_name": f"{b.USER}/{name}", "fork": False, "archived": False, "private": False, **flags}


def commit(message, date, sha="abc", parents=1, login=b.USER):
    return {
        "sha": sha,
        "author": {"login": login},
        "html_url": f"https://github.com/x/commit/{sha}",
        "parents": [{}] * parents,
        "commit": {"message": message, "committer": {"date": date}},
    }


def fake_api(repos, commits_by_repo):
    def get(path):
        if path.startswith(f"/users/{b.USER}/repos"):
            return repos
        if path.endswith("/languages"):
            return {"Python": 100}
        name = path.split("/")[3]
        return commits_by_repo[name]

    return get


class BuildReadmeTest(unittest.TestCase):
    def test_subject_takes_first_line_and_trims(self):
        self.assertEqual(b.subject("Fix sync\n\nlong body"), "Fix sync")
        long = " ".join(["word"] * 30)
        trimmed = b.subject(long)
        self.assertLessEqual(len(trimmed), b.MAX_SUBJECT)
        self.assertTrue(trimmed.endswith("word…"))

    def test_long_subject_keeps_its_first_clause(self):
        message = "Add Pip, an AI portfolio assistant; selected work case studies; fix OZi dates and CGPA"
        self.assertEqual(b.subject(message), "Add Pip, an AI portfolio assistant")

    def test_subject_drops_conventional_prefix(self):
        self.assertEqual(b.subject("feat(ui): add meters"), "Add meters")
        self.assertEqual(b.subject("fix!: stop double charge"), "Stop double charge")
        self.assertEqual(b.subject("Redesign the sign-in page"), "Redesign the sign-in page")

    def test_skips_commits_by_other_authors(self):
        get = fake_api(
            [repo("app")],
            {"app": [commit("Bump deps", "2026-01-03T00:00:00Z", login="dependabot[bot]"), commit("Add sync", "2026-01-02T00:00:00Z")]},
        )
        self.assertEqual([e["subject"] for e in b.recent_commits(get)], ["Add sync"])

    def test_skips_merges_forks_archived_and_profile_repo(self):
        get = fake_api(
            [repo("app"), repo("forked", fork=True), repo("old", archived=True), repo(b.USER)],
            {
                "app": [
                    commit("Merge branch 'x'", "2026-01-03T00:00:00Z", parents=2),
                    commit("Add sync", "2026-01-02T00:00:00Z", sha="s1"),
                ],
            },
        )
        self.assertEqual([e["subject"] for e in b.recent_commits(get)], ["Add sync"])

    def test_empty_repository_is_skipped(self):
        def get(path):
            if path.startswith(f"/users/{b.USER}/repos"):
                return [repo("empty"), repo("app")]
            if "/empty/" in path:
                raise urllib.error.HTTPError(path, 409, "Git Repository is empty.", {}, None)
            return [commit("Add sync", "2026-01-02T00:00:00Z")]

        self.assertEqual([e["repo"] for e in b.recent_commits(get)], ["app"])

    def test_sorts_newest_first_and_caps_each_repo(self):
        # The API returns newest first.
        commits = {
            name: [commit(f"{name}{i}", f"2026-0{month}-0{i}T00:00:00Z", sha=f"{name}{i}") for i in range(5, 0, -1)]
            for name, month in (("a", 1), ("b", 2), ("c", 3))
        }
        entries = b.recent_commits(fake_api([repo("a"), repo("b"), repo("c")], commits))
        self.assertEqual(len(entries), b.SHOWN)
        self.assertEqual([e["subject"] for e in entries], ["c5", "c4", "c3", "b5", "b4", "b3"])

    def test_replace_section_keeps_surroundings(self):
        expected = "intro\n<!-- recent_commits starts -->\nnew\n<!-- recent_commits ends -->\noutro\n"
        self.assertEqual(b.replace_section(README, "new"), expected)

    def test_missing_markers_is_an_error(self):
        with self.assertRaises(ValueError):
            b.replace_section("no markers", "new")

    def test_api_failure_leaves_readme_untouched(self):
        def broken(path):
            raise OSError("offline")

        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "README.md"
            path.write_text(README, encoding="utf-8")
            self.assertEqual(b.main(get=broken, readme=path, assets=pathlib.Path(d), sources={}), 0)
            self.assertEqual(path.read_text(encoding="utf-8"), README)

    def test_main_writes_rendered_commits(self):
        get = fake_api([repo("app")], {"app": [commit("Ship it", "2026-03-01T10:00:00Z", sha="z9")]})
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "README.md"
            path.write_text(README, encoding="utf-8")
            b.main(get=get, readme=path, assets=pathlib.Path(d), sources={})
            self.assertIn(
                "[Ship it](https://github.com/x/commit/z9)<br /><sub>app · 2026-03-01</sub>",
                path.read_text(encoding="utf-8"),
            )

    def test_ist_date_crosses_midnight(self):
        self.assertEqual(b.ist_date("2026-12-26T19:00:00Z"), date(2026, 12, 27))
        self.assertEqual(b.ist_date("2026-12-26T18:00:00Z"), date(2026, 12, 26))

    def test_commit_dates_follows_pages(self):
        pages = {1: [commit("c", "2026-12-01T10:00:00Z")] * 100, 2: [commit("c", "2026-12-02T10:00:00Z")] * 3}
        seen = []

        def get(path):
            page = int(path.rsplit("page=", 1)[1])
            seen.append(page)
            return pages[page]

        dates = b.commit_dates(get, [repo("app")], date(2026, 11, 1))
        self.assertEqual((len(dates), seen), (103, [1, 2]))

    def test_leetcode_reads_counts_and_contest_rank(self):
        def post(url, payload, headers):
            self.assertEqual(payload["variables"], {"u": b.HANDLE})
            return {"data": {
                "matchedUser": {"submitStatsGlobal": {"acSubmissionNum": [
                    {"difficulty": "All", "count": 10}, {"difficulty": "Easy", "count": 5},
                    {"difficulty": "Medium", "count": 4}, {"difficulty": "Hard", "count": 1}]}},
                "userContestRanking": {"rating": 1774.55, "topPercentage": 9.68}}}

        self.assertEqual(
            b.leetcode(post),
            {"solved": 10, "easy": 5, "medium": 4, "hard": 1, "rating": 1775, "top": 9.68},
        )

    def test_codeforces_counts_each_problem_once(self):
        def get(url):
            if "user.info" in url:
                return {"result": [{"maxRating": 1261}]}
            problem = {"contestId": 1, "index": "A"}
            return {"result": [
                {"verdict": "OK", "problem": problem},
                {"verdict": "OK", "problem": problem},
                {"verdict": "WRONG_ANSWER", "problem": {"contestId": 1, "index": "B"}},
                {"verdict": "OK", "problem": {"contestId": 2, "index": "A"}},
            ]}

        self.assertEqual(b.codeforces(get), {"solved": 2, "max_rating": 1261})

    def test_github_stats_counts_the_last_year_and_languages(self):
        today = date(2026, 12, 27)

        def get(path):
            if path.endswith("/languages"):
                return {"app": {"TypeScript": 95, "CSS": 5}, "infra": {"HCL": 60, "Shell": 38, "Makefile": 2}}[path.split("/")[3]]
            if "/app/" in path:
                return [commit("a", "2026-12-26T10:00:00Z"), commit("b", "2026-12-26T11:00:00Z"), commit("c", "2025-06-01T00:00:00Z")]
            return [commit("d", "2026-12-20T10:00:00Z")]

        stats = b.github_stats(get, [repo("app"), repo("infra")], today)
        self.assertEqual((stats["commits"], stats["active_days"]), (3, 2))
        self.assertEqual(stats["days"], {"2026-12-20": 1, "2026-12-26": 2, "2026-12-27": 0})
        self.assertEqual(stats["languages"], [["TypeScript", 1], ["HCL", 1], ["Shell", 1], ["CSS", 1]])

    def test_a_failing_source_keeps_its_last_numbers(self):
        def broken():
            raise OSError("blocked")

        previous = {"leetcode": {"solved": 600}, "codeforces": {"solved": 300}}
        data = b.gather(previous, {"leetcode": broken, "codeforces": lambda: {"solved": 388}})
        self.assertEqual(data, {"leetcode": {"solved": 600}, "codeforces": {"solved": 388}})


if __name__ == "__main__":
    unittest.main()
