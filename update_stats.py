#!/usr/bin/env python3
"""Fetch public GitHub stats and refresh the cards. Stdlib only — no third-party packages.

With GH_TOKEN set: uses GraphQL (followers, repos, contributions) plus the
REST endpoint for total stargazers. Without a token: writes empty stats and
still regenerates cards, so the build never fails.
"""
import json
import os
import subprocess
import sys
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))
LOGIN = "alirezamshk"

QUERY = """
query($login: String!) {
  user(login: $login) {
    followers { totalCount }
    repositories(first: 1, ownerAffiliations: OWNER) { totalCount }
    contributionsCollection { contributionCalendar { totalContributions } }
  }
}
"""


def _get(url, token=None):
    headers = {"User-Agent": "profile-stats-updater", "Accept": "application/vnd.github+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, headers=headers)
    with urllib.request.urlopen(req, timeout=30) as resp:
        return json.load(resp)


def fetch_stats(token):
    body = json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode()
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=body,
        headers={
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "profile-stats-updater",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        data = json.load(resp)
    if "errors" in data:
        raise RuntimeError(data["errors"])
    user = data["data"]["user"]

    total_stars = 0
    page = 1
    while page <= 5:
        repos = _get(
            f"https://api.github.com/users/{LOGIN}/repos?per_page=100&page={page}", token
        )
        total_stars += sum(r["stargazers_count"] for r in repos)
        if len(repos) < 100:
            break
        page += 1

    return {
        "followers": user["followers"]["totalCount"],
        "repos": user["repositories"]["totalCount"],
        "stars": total_stars,
        "contributions": user["contributionsCollection"]["contributionCalendar"][
            "totalContributions"
        ],
    }


def main():
    token = os.environ.get("GH_TOKEN")
    stats = {}
    if token:
        try:
            stats = fetch_stats(token)
        except Exception as exc:  # keep the build green on API hiccups
            print(f"warning: stats fetch failed: {exc}", file=sys.stderr)
    else:
        print("GH_TOKEN not set — stats omitted from cards", file=sys.stderr)

    with open(os.path.join(ROOT, "stats.json"), "w", encoding="utf-8") as f:
        json.dump(stats, f, indent=2)
    subprocess.run([sys.executable, os.path.join(ROOT, "generate.py")], check=True)


if __name__ == "__main__":
    main()
