"""Draw assets/activity.svg: the last year of contributions as a city, one building per week."""
import collections
import datetime
import json
import os
import random
import urllib.request
from xml.sax.saxutils import escape

QUERY = """query($login: String!) { user(login: $login) {
  contributionsCollection { contributionCalendar { totalContributions
    weeks { firstDay contributionDays { date contributionCount } } } }
  repositories(first: 100, ownerAffiliations: OWNER, privacy: PUBLIC, isFork: false) {
    totalCount nodes { primaryLanguage { name } } } } }"""

STYLE = """text{font-family:system-ui,-apple-system,"Segoe UI",sans-serif}
.b{transform-box:fill-box;transform-origin:bottom;animation:g .9s cubic-bezier(.2,.8,.2,1) backwards}
.f{animation:k 4s ease-in-out infinite}
@keyframes g{from{transform:scaleY(0)}}@keyframes k{50%{opacity:.35}}
@media(prefers-reduced-motion:reduce){.b,.f{animation:none}}"""


def fetch(login, token):
    request = urllib.request.Request(
        "https://api.github.com/graphql",
        json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        {"Authorization": f"Bearer {token}", "Content-Type": "application/json"},
    )
    with urllib.request.urlopen(request, timeout=30) as response:
        answer = json.load(response)
    if answer.get("errors"):
        raise SystemExit(f"GitHub API: {answer['errors']}")
    return answer["data"]["user"]


def draw(user):
    calendar, repos = user["contributionsCollection"]["contributionCalendar"], user["repositories"]
    weeks = [(datetime.date.fromisoformat(w["firstDay"]), sum(d["contributionCount"] for d in w["contributionDays"]))
             for w in calendar["weeks"]]
    today = calendar["weeks"][-1]["contributionDays"][-1]["date"]
    total, count = f"{calendar['totalContributions']:,}", repos["totalCount"]
    languages = collections.Counter(r["primaryLanguage"]["name"] for r in repos["nodes"] if r["primaryLanguage"])
    listed = escape(", ".join(f"{name} {n}" for name, n in languages.most_common(6)))
    tallest, step, base = max(max(n for _, n in weeks), 1), 876 / len(weeks), 322
    rng = random.Random(4)  # same windows every day, so only real changes show

    out = [f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 960 400" role="img" aria-labelledby="t d">
<title id="t">GitHub activity</title>
<desc id="d">{total} contributions in the last year, one building for each week. {count} public repositories.</desc>
<style>{STYLE}</style>
<rect width="960" height="400" fill="#0a1117"/>
<text x="42" y="76" font-size="50" font-weight="700" fill="#f1ece1">{total}</text>
<text x="42" y="106" font-size="19" fill="#ffb454">contributions in the last year</text>
<text x="918" y="76" font-size="50" font-weight="700" fill="#f1ece1" text-anchor="end">{count}</text>
<text x="918" y="106" font-size="19" fill="#ffb454" text-anchor="end">public repositories</text>"""]
    month = None
    for i, (start, n) in enumerate(weeks):
        x = 42 + i * step
        out.append(f'<g class="b" style="animation-delay:{i * .03:.2f}s">')
        for row in range(max(1, round(n / tallest * 22)) if n else 0):
            for side in range(2):
                tone = rng.random()
                colour = "#ffb454" if tone < .55 else "#6cb6ff" if tone < .7 else "#f1ece1"
                flicker = f' class="f" style="animation-delay:{rng.random() * 4:.1f}s"' if rng.random() < .25 else ""
                out.append(f'<rect{flicker} x="{x + side * 7:.1f}" y="{base - 8 - row * 8.4:.1f}" width="4" height="4" fill="{colour}"/>')
        out.append("</g>")
        if start.day <= 7 and start.month != month and i < len(weeks) - 1:
            month = start.month
            out.append(f'<text x="{x:.0f}" y="{base + 23}" font-size="14" fill="#aab3b8">{start:%b}</text>')
    date = datetime.date.fromisoformat(today)
    out.append(f"""<path d="M42 {base + 3}H918" stroke="#33404a"/>
<text x="42" y="378" font-size="16" fill="#aab3b8">Main language by repository: <tspan fill="#f1ece1">{listed}</tspan></text>
<text x="918" y="378" font-size="14" fill="#aab3b8" text-anchor="end">{date.day} {date:%b %Y}</text>
</svg>
""")
    return "\n".join(out)


if __name__ == "__main__":
    svg = draw(fetch(os.environ["LOGIN"], os.environ["GITHUB_TOKEN"]))
    with open("assets/activity.svg", "w", encoding="utf-8") as file:
        file.write(svg)
