"""Refresh the profile: the "Recently shipped" column of README.md, the statistics panel
(assets/stats-*.svg, from GitHub, LeetCode and Codeforces) and the static art from art.py.

Runs daily in GitHub Actions (.github/workflows/build.yml). Standard library only.
Each source fails on its own: if one can't be reached, its last numbers are kept
(assets/stats.json) and nothing is blanked.
"""

import json
import os
import pathlib
import re
import sys
import urllib.error
import urllib.request
from collections import Counter
from datetime import datetime, timedelta, timezone

import art

USER = "naitikjasani"
HANDLE = "flicktoss"  # LeetCode and Codeforces
API = "https://api.github.com"
SHOWN = 6
PER_REPO = 3
MAX_SUBJECT = 70
HEAT_WEEKS = 26
MIN_LANGUAGE_SHARE = 0.05
README = pathlib.Path(__file__).parent / "README.md"
MARKER = "recent_commits"
IST = timezone(timedelta(hours=5, minutes=30))
LANGUAGE_NAMES = {"PLpgSQL": "SQL"}


def http_json(url, payload=None, headers=None):
    request = urllib.request.Request(
        url,
        data=None if payload is None else json.dumps(payload).encode(),
        headers={"User-Agent": "profile-readme-builder", **(headers or {})},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        return json.load(response)


def fetch(path):
    headers = {"Accept": "application/vnd.github+json"}
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    return http_json(API + path, headers=headers)


# --------------------------------------------------------------------------- commits

CONVENTIONAL_PREFIX = re.compile(r"^[a-z]+(\([^)]*\))?!?:\s*")


def subject(message):
    lines = message.strip().splitlines()
    line = lines[0].strip() if lines else ""
    stripped = CONVENTIONAL_PREFIX.sub("", line)
    if stripped != line and stripped:
        line = stripped[0].upper() + stripped[1:]
    if len(line) <= MAX_SUBJECT:
        return line
    first_clause = line.split(";")[0].strip()
    if len(first_clause) <= MAX_SUBJECT:
        return first_clause
    cut = first_clause[: MAX_SUBJECT - 1].rsplit(" ", 1)[0].rstrip(",:")
    return cut + "…"


def is_mine(commit):
    # The commits API's author= filter lags behind new pushes, so check the author here.
    return (commit.get("author") or {}).get("login") == USER


def is_merge(commit):
    return len(commit.get("parents", [])) > 1 or commit["commit"]["message"].startswith("Merge ")


def public_repos(get=fetch):
    repos = get(f"/users/{USER}/repos?type=owner&sort=pushed&per_page=100")
    return [r for r in repos if not (r["fork"] or r["archived"] or r["private"] or r["name"] == USER)]


def repo_commits(get, repo, query):
    try:
        commits = get(f"/repos/{repo['full_name']}/commits?{query}")
    except urllib.error.HTTPError as error:
        if error.code == 409:  # an empty repository has no commits to list
            return []
        raise
    return [commit for commit in commits if is_mine(commit) and not is_merge(commit)]


def recent_commits(get=fetch, repos=None):
    entries = []
    for repo in public_repos(get) if repos is None else repos:
        mine = repo_commits(get, repo, "per_page=20")
        for commit in mine[:PER_REPO]:
            entries.append(
                {
                    "repo": repo["name"],
                    "subject": subject(commit["commit"]["message"]),
                    "url": commit["html_url"],
                    "date": commit["commit"]["committer"]["date"],
                }
            )
    entries.sort(key=lambda entry: entry["date"], reverse=True)
    return entries[:SHOWN]


def ist_date(timestamp):
    return datetime.fromisoformat(timestamp.replace("Z", "+00:00")).astimezone(IST).date()


def commit_dates(get, repos, since):
    dates = []
    for repo in repos:
        page = 1
        while True:
            query = f"since={since.isoformat()}T00:00:00Z&per_page=100&page={page}"
            batch = repo_commits(get, repo, query)
            dates.extend(ist_date(commit["commit"]["committer"]["date"]) for commit in batch)
            if len(batch) < 100:
                break
            page += 1
    return dates


# --------------------------------------------------------------------------- statistics


def github_stats(get, repos, today):
    year_ago = today - timedelta(days=365)
    dates = [day for day in commit_dates(get, repos, year_ago) if year_ago < day <= today]
    per_day = Counter(dates)

    # The activity grid: the last HEAT_WEEKS weeks, starting at the first week with a commit.
    window = today - timedelta(weeks=HEAT_WEEKS) + timedelta(days=1)
    days = {day.isoformat(): count for day, count in sorted(per_day.items()) if day >= window}
    if days:
        days.setdefault(today.isoformat(), 0)

    # Languages: a repository counts for each language that is at least 5% of its code.
    used, size = Counter(), Counter()
    for repo in repos:
        breakdown = get(f"/repos/{repo['full_name']}/languages")
        total = sum(breakdown.values())
        for name, amount in breakdown.items():
            name = LANGUAGE_NAMES.get(name, name)
            size[name] += amount
            if total and amount / total >= MIN_LANGUAGE_SHARE:
                used[name] += 1
    languages = sorted(used.items(), key=lambda item: (-item[1], -size[item[0]], item[0]))[:5]

    return {
        "commits": len(dates),
        "active_days": len(per_day),
        "languages": [[name, count] for name, count in languages],
        "days": days,
    }


def leetcode(post=http_json):
    query = (
        "query($u:String!){matchedUser(username:$u){submitStatsGlobal{acSubmissionNum{difficulty count}}}"
        " userContestRanking(username:$u){rating topPercentage}}"
    )
    data = post(
        "https://leetcode.com/graphql",
        {"query": query, "variables": {"u": HANDLE}},
        {"Content-Type": "application/json", "Referer": "https://leetcode.com"},
    )["data"]
    counts = {row["difficulty"].lower(): row["count"] for row in data["matchedUser"]["submitStatsGlobal"]["acSubmissionNum"]}
    contest = data.get("userContestRanking") or {}
    return {
        "solved": counts["all"],
        "easy": counts["easy"],
        "medium": counts["medium"],
        "hard": counts["hard"],
        "rating": round(contest["rating"]) if contest.get("rating") else None,
        "top": contest.get("topPercentage"),
    }


def codeforces(get=http_json):
    info = get(f"https://codeforces.com/api/user.info?handles={HANDLE}")["result"][0]
    submissions = get(f"https://codeforces.com/api/user.status?handle={HANDLE}")["result"]
    solved = {
        (s["problem"].get("contestId"), s["problem"].get("problemsetName"), s["problem"]["index"])
        for s in submissions
        if s.get("verdict") == "OK"
    }
    return {"solved": len(solved), "max_rating": info.get("maxRating")}


def gather(previous, sources):
    """Run each source; one that fails keeps its last numbers."""
    data = dict(previous)
    for name, source in sources.items():
        try:
            data[name] = source()
        except Exception as error:  # network, blocked, unexpected payload
            print(f"Kept the last {name} numbers: {error}", file=sys.stderr)
    return data


# --------------------------------------------------------------------------- README


def render(entries):
    return "\n\n".join(
        f"[{entry['subject'].replace('[', '(').replace(']', ')')}]({entry['url']})"
        f"<br /><sub>{entry['repo']} · {entry['date'][:10]}</sub>"
        for entry in entries
    )


def replace_section(text, content):
    pattern = re.compile(rf"(<!-- {MARKER} starts -->).*?(<!-- {MARKER} ends -->)", re.DOTALL)
    if not pattern.search(text):
        raise ValueError(f"README is missing the {MARKER} markers")
    return pattern.sub(lambda m: f"{m.group(1)}\n{content}\n{m.group(2)}", text)


def main(get=fetch, readme=README, assets=art.OUT, today=None, sources=None):
    today = today or datetime.now(IST).date()
    if art.write_static(assets):
        print("Redrew the static art.")

    stats_file = assets / "stats.json"
    previous = json.loads(stats_file.read_text(encoding="utf-8")) if stats_file.exists() else {}
    if sources is None:
        sources = {"leetcode": leetcode, "codeforces": codeforces}

    entries = None
    try:
        repos = public_repos(get)
        entries = recent_commits(get, repos)
        sources = {**sources, "github": lambda: github_stats(get, repos, today)}
    except Exception as error:  # network, rate limit, unexpected payload
        print(f"Left the commit list and GitHub numbers unchanged: {error}", file=sys.stderr)

    data = gather(previous, sources)
    if data != previous:
        stats_file.write_text(json.dumps(data, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    if data:
        for theme in art.THEMES:
            art.write("stats", theme, art.stats(data, theme), assets)

    if not entries:
        print("No commits found; left README unchanged.", file=sys.stderr)
        return 0
    text = readme.read_text(encoding="utf-8")
    updated = replace_section(text, render(entries))
    if updated != text:
        readme.write_text(updated, encoding="utf-8")
        print(f"Updated with {art.plural(len(entries), 'commit')}.")
    else:
        print("Already up to date.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
