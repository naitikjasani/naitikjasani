"""Refresh the "Recently shipped" column of README.md from my public commits.

Runs daily in GitHub Actions (.github/workflows/build.yml). Standard library only.
If GitHub can't be reached, the README is left exactly as it was.
"""

import json
import os
import pathlib
import re
import sys
import urllib.error
import urllib.request

USER = "naitikjasani"
API = "https://api.github.com"
SHOWN = 6
PER_REPO = 3
MAX_SUBJECT = 70
README = pathlib.Path(__file__).parent / "README.md"
MARKER = "recent_commits"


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


def recent_commits(get=fetch):
    repos = get(f"/users/{USER}/repos?type=owner&sort=pushed&per_page=100")
    entries = []
    for repo in repos:
        if repo["fork"] or repo["archived"] or repo["private"] or repo["name"] == USER:
            continue
        try:
            commits = get(f"/repos/{repo['full_name']}/commits?per_page=20")
        except urllib.error.HTTPError as error:
            if error.code == 409:  # an empty repository has no commits to list
                continue
            raise
        mine = [commit for commit in commits if is_mine(commit) and not is_merge(commit)]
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


def main(get=fetch, readme=README):
    try:
        entries = recent_commits(get)
    except Exception as error:  # network, rate limit, unexpected payload
        print(f"Left README unchanged: {error}", file=sys.stderr)
        return 0
    if not entries:
        print("No commits found; left README unchanged.", file=sys.stderr)
        return 0
    text = readme.read_text(encoding="utf-8")
    updated = replace_section(text, render(entries))
    if updated != text:
        readme.write_text(updated, encoding="utf-8")
        print(f"Updated with {len(entries)} commits.")
    else:
        print("Already up to date.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
