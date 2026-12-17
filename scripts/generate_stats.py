#!/usr/bin/env python3
"""Generate GitHub profile stat cards (tokyonight theme) as SVGs into dist/.

Cards:
  dist/stats.svg      - repos / stars / followers / member since
  dist/languages.svg  - language distribution bars (bytes of code)

Uses only the Python standard library. Data is fetched live from the
GitHub REST API, so every run reflects the current state of the account.
"""

import json
import os
import urllib.request
from xml.sax.saxutils import escape

OWNER = os.environ.get("REPO_OWNER", "IloveSinigang666")
TOKEN = os.environ.get("GITHUB_TOKEN", "")
OUT_DIR = os.environ.get("OUT_DIR", "dist")

FONT = "Segoe UI,Ubuntu,Helvetica,Arial,sans-serif"

# Official GitHub language colors (subset)
LANG_COLORS = {
    "Python": "#3572A5", "Rust": "#dea584", "Shell": "#89e051", "HTML": "#e34c26",
    "TypeScript": "#3178c6", "JavaScript": "#f1e05a", "CSS": "#663399",
    "PowerShell": "#012456", "C": "#555555", "C++": "#f34b7d", "C#": "#178600",
    "Java": "#b07219", "Go": "#00ADD8", "Lua": "#000080", "Jinja": "#a52a22",
    "Dockerfile": "#384d54", "Makefile": "#427819", "Kotlin": "#A97BFF",
    "Swift": "#F05138", "Ruby": "#701516", "PHP": "#4F5D95", "Dart": "#00B4AB",
}
DEFAULT_COLOR = "#8b949e"

# Palettes: light-mode values, auto-switched via CSS media query
LIGHT = {"bg": "#f4f4f8", "bo": "#d8d8e0", "hd": "#7c4dcf", "tx": "#24292f", "su": "#57606a", "tr": "#e1e4ea"}
DARK = {"bg": "#16161e", "bo": "#2a2e42", "hd": "#bb9af7", "tx": "#c0caf5", "su": "#565f89", "tr": "#1f2335"}


def api(url):
    req = urllib.request.Request(url, headers={
        "Accept": "application/vnd.github+json",
        "User-Agent": "profile-stats-generator",
    })
    if TOKEN:
        req.add_header("Authorization", f"Bearer {TOKEN}")
    with urllib.request.urlopen(req, timeout=30) as res:
        return json.load(res)


def fetch_data():
    user = api(f"https://api.github.com/users/{OWNER}")
    repos = api(f"https://api.github.com/users/{OWNER}/repos?per_page=100&sort=updated")
    langs = {}
    for repo in repos:
        # NOTE: GitHub's `size` field is lazily recomputed and can read 0 for
        # freshly pushed repos, so it is not used as a filter. Empty repos
        # simply return {} from the languages endpoint, which adds nothing.
        try:
            for lang, count in api(repo["languages_url"]).items():
                langs[lang] = langs.get(lang, 0) + count
        except Exception:
            pass  # one repo failing should not break the card
    return {
        "repos": user.get("public_repos", 0),
        "stars": sum(r.get("stargazers_count", 0) for r in repos),
        "followers": user.get("followers", 0),
        "since": user.get("created_at", "")[:4],
        "langs": langs,
    }


# which CSS property each palette key controls
CSS_PROP = {"bo": "stroke"}


def style_block():
    def css(pal):
        return " ".join(f".{k}{{{CSS_PROP.get(k, 'fill')}:{v}}}" for k, v in pal.items())
    return f"<style>{css(LIGHT)}@media (prefers-color-scheme:dark){{{css(DARK)}}}</style>"


def card_frame(title):
    return (
        f'<svg width="340" height="200" viewBox="0 0 340 200" xmlns="http://www.w3.org/2000/svg">'
        f'{style_block()}'
        f'<rect class="bg bo" x="0.5" y="0.5" width="339" height="199" rx="10" stroke-width="1"/>'
        f'<text class="hd" x="24" y="42" font-family="{FONT}" font-size="16" font-weight="600">{escape(title)}</text>'
    )


def stats_svg(data):
    rows = [
        ("Total Repos", data["repos"]),
        ("Total Stars", data["stars"]),
        ("Followers", data["followers"]),
        ("GitHub Since", data["since"]),
    ]
    body = [card_frame("GitHub Stats")]
    y = 78
    for label, value in rows:
        body.append(f'<text class="tx" x="24" y="{y}" font-family="{FONT}" font-size="14">{escape(str(label))}</text>')
        body.append(f'<text class="tx" x="316" y="{y}" text-anchor="end" font-family="{FONT}" font-size="14" font-weight="600">{escape(str(value))}</text>')
        y += 30
    body.append(f'<text class="su" x="316" y="188" text-anchor="end" font-family="{FONT}" font-size="9">auto-updated every 6h</text>')
    body.append("</svg>")
    return "".join(body)


def languages_svg(data):
    total = sum(data["langs"].values())
    body = [card_frame("Languages")]
    if not total:
        body.append(f'<text class="su" x="24" y="100" font-family="{FONT}" font-size="13">No public code yet</text>')
        body.append("</svg>")
        return "".join(body)

    top = sorted(data["langs"].items(), key=lambda kv: kv[1], reverse=True)[:5]
    y = 68
    for lang, count in top:
        pct = count / total * 100
        color = LANG_COLORS.get(lang, DEFAULT_COLOR)
        bar_w = max(2, round(292 * pct / 100))
        body.append(f'<text class="tx" x="24" y="{y}" font-family="{FONT}" font-size="12">{escape(lang)}</text>')
        body.append(f'<text class="su" x="316" y="{y}" text-anchor="end" font-family="{FONT}" font-size="11">{pct:.1f}%</text>')
        body.append(f'<rect class="tr" x="24" y="{y + 6}" width="292" height="8" rx="4"/>')
        body.append(f'<rect x="24" y="{y + 6}" width="{bar_w}" height="8" rx="4" fill="{color}"/>')
        y += 26
    body.append(f'<text class="su" x="316" y="188" text-anchor="end" font-family="{FONT}" font-size="9">by bytes of code</text>')
    body.append("</svg>")
    return "".join(body)


def main():
    data = fetch_data()
    os.makedirs(OUT_DIR, exist_ok=True)
    for name, svg in (("stats.svg", stats_svg(data)), ("languages.svg", languages_svg(data))):
        path = os.path.join(OUT_DIR, name)
        with open(path, "w", encoding="utf-8") as fh:
            fh.write(svg)
        print(f"wrote {path}")


if __name__ == "__main__":
    main()
