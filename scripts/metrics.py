"""Read only public, original code repositories. The profile itself is excluded."""

import json
import os
from collections import Counter
from datetime import date, datetime, timedelta, timezone
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

OWNER = "prysmourne"
SUMMARIES = {
    "ZET": "Remote play and desktop streaming.",
    "deadlock-randomizer": "Random heroes and item builds for Deadlock.",
}


def api(path, params=None):
    target = "https://api.github.com" + path
    if params:
        target += "?" + urlencode(params)
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "prysmourne-profile",
    }
    if token := os.environ.get("GITHUB_TOKEN"):
        headers["Authorization"] = "Bearer " + token
    with urlopen(Request(target, headers=headers), timeout=30) as response:
        return json.load(response)


def pages(path, **params):
    page = 1
    while True:
        rows = api(path, dict(params, page=page, per_page=100))
        yield from rows
        if len(rows) < 100:
            return
        page += 1


def load():
    end = datetime.now(timezone.utc).date()
    start = end - timedelta(days=end.weekday(), weeks=51)
    counts = [0] * ((end - start).days + 1)
    repos, languages = [], Counter()
    for repo in pages(f"/users/{OWNER}/repos", type="owner"):
        if repo["private"] or repo["fork"] or repo["name"].lower() == OWNER:
            continue
        name = repo["name"]
        path = f"/repos/{OWNER}/{name}"
        languages.update(api(path + "/languages"))
        summary = SUMMARIES.get(name, repo["description"] or "")
        repos.append((name, repo["language"] or "", repo["stargazers_count"], summary))
        try:
            for commit in pages(
                path + "/commits", author=OWNER, since=f"{start}T00:00:00Z"
            ):
                index = (
                    date.fromisoformat(commit["commit"]["author"]["date"][:10]) - start
                ).days
                if 0 <= index < len(counts):
                    counts[index] += 1
        except HTTPError as error:
            if (
                error.code != 409
                or "Git Repository is empty" not in error.read().decode()
            ):
                raise
    ranked = sorted(repos, key=lambda r: (r[0] != "ZET", -r[2], r[0].lower()))[:3]
    top = languages.most_common(3)
    if others := sum(languages.values()) - sum(v for _, v in top):
        top.append(("Other", others))
    # Allocate tenths by largest remainder so rounded percentages add to 100.
    total = sum(languages.values())
    fractions = [divmod(v * 1000, total) for _, v in top]
    tenths = [q for q, _ in fractions]
    for index in sorted(range(len(top)), key=lambda i: -fractions[i][1])[
        : 1000 - sum(tenths)
    ]:
        tenths[index] += 1
    colors = ["#f3f3f3", "#bbbbbb", "#858585", "#515151"]
    langs = [(name, tenths[i] / 10, colors[i]) for i, (name, _) in enumerate(top)]
    return start, end, counts, sum(r[2] for r in repos), ranked, langs
