"""Read only public, original code repositories. The profile itself is excluded."""

import json
import os
from collections import Counter
from urllib.parse import urlencode
from urllib.request import Request, urlopen

OWNER = "prysmourne"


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


def language_shares():
    languages = Counter()
    for repo in pages(f"/users/{OWNER}/repos", type="owner"):
        if repo["private"] or repo["fork"] or repo["name"].lower() == OWNER:
            continue
        languages.update(api(f"/repos/{OWNER}/{repo['name']}/languages"))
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
    return [(name, tenths[i]) for i, (name, _) in enumerate(top)]
