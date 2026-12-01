#!/usr/bin/env python3
"""Regenerates assets/stats.svg from the GitHub API (public data only, standard library only).

Run locally:   python3 scripts/update_stats.py
Run by GitHub: .github/workflows/update-stats.yml (daily). GITHUB_TOKEN raises the API rate limit; it is optional.
If the API cannot be reached the existing stats.svg is left untouched.
"""
import datetime as dt
import json
import os
import sys
import urllib.request
from xml.sax.saxutils import escape

USER = os.environ.get("PROFILE_USER", "Meharab-Islam")
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "assets", "stats.svg")

SANS = "-apple-system, 'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
MONO = "'SFMono-Regular', Menlo, Consolas, 'Liberation Mono', monospace"
BG0, BG1 = "#0A1226", "#12214A"
BLUE, BLUE2, CYAN, GREEN = "#2E5AAC", "#3B82F6", "#22D3EE", "#34D399"
TEXT, MUTED, LINE = "#E8EEFC", "#93A1C4", "rgba(148,163,184,0.18)"


def get(url):
    headers = {"User-Agent": "profile-stats", "Accept": "application/vnd.github+json"}
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=30) as r:
        return json.load(r)


def collect():
    user = get(f"https://api.github.com/users/{USER}")
    repos, page = [], 1
    while True:
        chunk = get(f"https://api.github.com/users/{USER}/repos?per_page=100&type=owner&page={page}")
        repos += chunk
        if len(chunk) < 100:
            break
        page += 1
    own = [r for r in repos if not r["fork"]]
    created = dt.datetime.fromisoformat(user["created_at"].replace("Z", "+00:00"))
    years = int((dt.datetime.now(dt.timezone.utc) - created).days / 365.25)
    return {
        "repos": user["public_repos"],
        "stars": sum(r["stargazers_count"] for r in own),
        "followers": user["followers"],
        "years": years,
        "since": user["created_at"][:4],
    }


def render(d):
    W, H = 1100, 230
    items = [
        (str(d["repos"]), "PUBLIC REPOS", "open on GitHub", BLUE2),
        (str(d["years"]), "YEARS ON GITHUB", f"member since {d['since']}", GREEN),
        (str(d["stars"]), "STARS", "earned on my repositories", CYAN),
        (str(d["followers"]), "FOLLOWERS", "developers following my work", BLUE2),
    ]
    gap = 16
    tw = (W - 48 - gap * 3) / 4
    tiles = ""
    for i, (big, kicker, sub, color) in enumerate(items):
        x = 24 + i * (tw + gap)
        tiles += f"""
<g transform="translate({x:.1f},58)">
  <rect x="0.5" y="0.5" width="{tw-1:.1f}" height="120" rx="16" fill="rgba(255,255,255,0.035)" stroke="{color}" stroke-opacity="0.5"/>
  <rect width="{tw:.1f}" height="4" rx="2" fill="{color}"/>
  <text x="22" y="66" font-family="{SANS}" font-size="48" font-weight="800" fill="{color}" letter-spacing="-1">{escape(big)}</text>
  <text x="22" y="92" font-family="{MONO}" font-size="12" letter-spacing="1.6" fill="{TEXT}">{kicker}</text>
  <text x="22" y="110" font-family="{SANS}" font-size="12.5" fill="{MUTED}">{escape(sub)}</text>
</g>"""
    today = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d")
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" role="img" aria-label="GitHub numbers for {USER}">
<defs>
<linearGradient id="bg" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="{BG0}"/><stop offset="1" stop-color="{BG1}"/></linearGradient>
</defs>
<rect x="0.5" y="0.5" width="{W-1}" height="{H-1}" rx="20" fill="url(#bg)" stroke="{LINE}"/>
<text x="26" y="40" font-family="{MONO}" font-size="12.5" letter-spacing="2" fill="{CYAN}">GITHUB · @{escape(USER)}</text>
{tiles}
<text x="{W-26}" y="{H-20}" font-family="{MONO}" font-size="11.5" fill="{MUTED}" text-anchor="end">updated automatically · {today}</text>
<circle cx="30" cy="{H-24}" r="4" fill="{GREEN}"><animate attributeName="opacity" values="1;.35;1" dur="2.6s" repeatCount="indefinite"/></circle>
<text x="44" y="{H-20}" font-family="{MONO}" font-size="11.5" fill="{MUTED}">live data from the GitHub API</text>
</svg>
"""


def main():
    try:
        data = collect()
    except Exception as exc:  # network, rate limit, ...: keep the previous image
        print(f"stats not updated: {exc}", file=sys.stderr)
        return 0
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(render(data))
    print("stats.svg updated:", data)
    return 0


if __name__ == "__main__":
    sys.exit(main())
