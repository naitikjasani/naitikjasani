"""Refresh the profile from my public commits: the "Recently shipped" column of README.md
and the weekly activity chart (assets/activity-*.svg), plus the static art from art.py.

Runs daily in GitHub Actions (.github/workflows/build.yml). Standard library only.
If GitHub can't be reached, the README and chart are left exactly as they were.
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
API = "https://api.github.com"
SHOWN = 6
PER_REPO = 3
MAX_SUBJECT = 70
README = pathlib.Path(__file__).parent / "README.md"
MARKER = "recent_commits"
WEEKS = 26
IST = timezone(timedelta(hours=5, minutes=30))


def fetch(path):
    request = urllib.request.Request(API + path, headers={"Accept": "application/vnd.github+json"})
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        request.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(request, timeout=20) as response:
        return json.load(response)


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


def week_start(day):
    return day - timedelta(days=day.weekday())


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


def weekly_counts(dates, today):
    """Commits per week (Monday start) over the last WEEKS weeks, from the first active week."""
    end = week_start(today)
    window_start = end - timedelta(weeks=WEEKS - 1)
    counts = Counter(week_start(day) for day in dates if window_start <= day <= today)
    if not counts:
        return []
    start = min(counts)
    weeks = (end - start).days // 7 + 1
    return [(start + timedelta(weeks=i), counts.get(start + timedelta(weeks=i), 0)) for i in range(weeks)]


def since_label(weeks):
    first = weeks[0][0]
    return f"the week of {first.day} {art.MONTHS[first.month - 1]} {first.year}"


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


def main(get=fetch, readme=README, assets=art.OUT, today=None):
    today = today or datetime.now(IST).date()
    if art.write_static(assets):
        print("Redrew the static art.")
    try:
        repos = public_repos(get)
        entries = recent_commits(get, repos)
        weeks = weekly_counts(commit_dates(get, repos, today - timedelta(weeks=WEEKS)), today)
    except Exception as error:  # network, rate limit, unexpected payload
        print(f"Left README and chart unchanged: {error}", file=sys.stderr)
        return 0
    if weeks:
        for theme in art.THEMES:
            art.write("activity", theme, art.activity(weeks, theme, since_label(weeks)), assets)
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
