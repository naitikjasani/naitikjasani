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
            self.assertEqual(b.main(get=broken, readme=path, assets=pathlib.Path(d)), 0)
            self.assertEqual(path.read_text(encoding="utf-8"), README)

    def test_main_writes_rendered_commits(self):
        get = fake_api([repo("app")], {"app": [commit("Ship it", "2026-03-01T10:00:00Z", sha="z9")]})
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "README.md"
            path.write_text(README, encoding="utf-8")
            b.main(get=get, readme=path, assets=pathlib.Path(d))
            self.assertIn(
                "[Ship it](https://github.com/x/commit/z9)<br /><sub>app · 2026-03-01</sub>",
                path.read_text(encoding="utf-8"),
            )

    def test_ist_date_crosses_midnight(self):
        self.assertEqual(b.ist_date("2026-12-26T19:00:00Z"), date(2026, 12, 27))
        self.assertEqual(b.ist_date("2026-12-26T18:00:00Z"), date(2026, 12, 26))

    def test_weekly_counts_start_at_first_active_week(self):
        today = date(2026, 12, 27)  # a Sunday
        dates = [date(2026, 12, 2), date(2026, 12, 3), date(2026, 12, 21), date(2026, 12, 27), date(2025, 1, 1)]
        self.assertEqual(
            b.weekly_counts(dates, today),
            [(date(2026, 11, 30), 2), (date(2026, 12, 7), 0), (date(2026, 12, 14), 0), (date(2026, 12, 21), 2)],
        )
        self.assertEqual(b.weekly_counts([], today), [])

    def test_commit_dates_follows_pages(self):
        pages = {1: [commit("c", "2026-12-01T10:00:00Z")] * 100, 2: [commit("c", "2026-12-02T10:00:00Z")] * 3}
        seen = []

        def get(path):
            page = int(path.rsplit("page=", 1)[1])
            seen.append(page)
            return pages[page]

        dates = b.commit_dates(get, [repo("app")], date(2026, 11, 1))
        self.assertEqual((len(dates), seen), (103, [1, 2]))

    def test_main_draws_the_activity_chart(self):
        get = fake_api([repo("app")], {"app": [commit("Ship it", "2026-12-24T10:00:00Z", sha="z9")]})
        with tempfile.TemporaryDirectory() as d:
            path = pathlib.Path(d) / "README.md"
            path.write_text(README, encoding="utf-8")
            b.main(get=get, readme=path, assets=pathlib.Path(d), today=date(2026, 12, 27))
            chart = (pathlib.Path(d) / "activity-dark.svg").read_text(encoding="utf-8")
            self.assertIn(": 1 commit<", chart)
            self.assertIn("the week of 21 Dec 2026", chart)


if __name__ == "__main__":
    unittest.main()
