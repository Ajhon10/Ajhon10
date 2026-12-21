import json
import os
from collections import Counter
from datetime import UTC, datetime, timedelta
from html import escape
from pathlib import Path
from urllib.request import Request, urlopen

from PIL import Image, ImageDraw, ImageFont

ACCOUNT = "Ajhon10"
OUTPUT = Path(__file__).resolve().parents[1] / "_site"
SCOPE = "Public repositories owned by Ajhon10, excluding forks and the profile repository."
SCALE = 2
WIDTH = 520
INK = "#0d1928"
CARD = "#16263a"
TRACK = "#23374c"
TEXT = "#f3f8fc"
MUTED = "#b6c7d9"
ACCENT = "#70ebcb"


def public_repositories():
    headers = {
        "Accept": "application/vnd.github+json",
        "User-Agent": "Ajhon10-profile-dashboard",
        "X-GitHub-Api-Version": "2026-03-10",
    }
    token = os.environ.get("GH_TOKEN")
    if token:
        headers["Authorization"] = f"Bearer {token}"
    url = f"https://api.github.com/users/{ACCOUNT}/repos?type=owner&per_page=100"
    page = 1
    while True:
        request = Request(f"{url}&page={page}", headers=headers)
        with urlopen(request, timeout=25) as response:
            repositories = json.load(response)
        for repo in repositories:
            if repo["visibility"] == "public" and not repo["fork"] and repo["name"].casefold() != ACCOUNT.casefold():
                yield repo
        if len(repositories) < 100:
            return
        page += 1


def summarize(repositories, now):
    cutoff = now - timedelta(days=30)
    pushed = sum(
        cutoff <= datetime.fromisoformat(repo["pushed_at"]) <= now
        for repo in repositories
        if repo["pushed_at"]
    )
    counts = Counter(repo["language"] for repo in repositories if repo["language"])
    languages = sorted(counts.items(), key=lambda item: (-item[1], item[0].casefold()))
    metrics = [
        ("Public repos", len(repositories)),
        ("Pushed in 30d", pushed),
        ("Primary languages", len(languages)),
    ]
    return metrics, languages


def render_chart(path, metrics, languages, updated):
    chart_rows = languages[:5]
    if len(languages) > 5:
        chart_rows.append(("Other languages", sum(count for _, count in languages[5:])))
    height = 234 + 34 * max(len(chart_rows), 1)
    image = Image.new("RGB", (WIDTH * SCALE, height * SCALE), INK)
    draw = ImageDraw.Draw(image)

    def panel(left, top, right, bottom, color, radius=0):
        bounds = tuple(round(value * SCALE) for value in (left, top, right, bottom))
        draw.rounded_rectangle(bounds, radius * SCALE, fill=color)

    def label(x, y, value, size, color=TEXT, anchor="lt", max_width=None):
        font = ImageFont.load_default(size * SCALE)
        value = str(value)
        if max_width and draw.textlength(value, font) > max_width * SCALE:
            end = len(value)
            while draw.textlength(value[:end] + "…", font) > max_width * SCALE:
                end -= 1
            value = value[:end] + "…"
        draw.text((x * SCALE, y * SCALE), value, fill=color, font=font, anchor=anchor)

    panel(22, 25, 26, 54, ACCENT, 2)
    label(36, 26, "Repository activity", 30)

    for index, (name, value) in enumerate(metrics):
        left = 22 + index * 162
        panel(left, 74, left + 152, 158, CARD, 10)
        label(left + 12, 87, value, 37, ACCENT)
        card_name = "Languages" if name == "Primary languages" else name
        label(left + 12, 130, card_name, 17, MUTED)

    label(22, 181, "Repositories by primary language", 21)
    if chart_rows:
        max_count = max(count for _, count in chart_rows)
        for index, (language, count) in enumerate(chart_rows):
            y = 216 + index * 34
            label(22, y, language, 17, MUTED, max_width=153)
            panel(190, y + 3, 456, y + 12, TRACK, 4)
            panel(190, y + 3, 190 + 266 * count / max_count, y + 12, ACCENT, 4)
            label(496, y, count, 17, anchor="rt")
    else:
        label(22, 216, "No primary languages reported", 17, MUTED)

    label(22, height - 23, f"Updated {updated}", 15, MUTED)
    image.save(path, format="PNG", optimize=True)


def render_text(path, metrics, languages, updated):
    totals = "".join(f"<dt>{escape(name)}</dt><dd>{count}</dd>" for name, count in metrics)
    rows = "".join(f'<tr><th scope="row">{escape(name)}</th><td>{count}</td></tr>' for name, count in languages)
    if not rows:
        rows = '<tr><td colspan="2">No primary languages reported</td></tr>'
    path.write_text(
        f"""<!doctype html>
<html lang="en">
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="color-scheme" content="light dark">
<title>Jhon Lisley Jeresano | GitHub dashboard</title>
<style>
  body {{ margin: 0; font: 1rem/1.55 system-ui, sans-serif; }}
  main {{ max-width: 38rem; margin: 2rem auto; padding: 0 1.25rem; }}
  h1 {{ line-height: 1.15; }}
  dl {{ display: grid; grid-template-columns: 1fr auto; gap: .4rem 1rem; }}
  dd {{ margin: 0; font-weight: 700; }}
  table {{ width: 100%; border-collapse: collapse; text-align: left; }}
  th, td {{ padding: .45rem .4rem; border-bottom: 1px solid GrayText; }}
  th:last-child, td:last-child {{ text-align: right; }}
</style>
<main>
  <a href="https://github.com/{ACCOUNT}">Jhon Lisley Jeresano on GitHub</a>
  <h1>GitHub dashboard</h1>
  <p>{SCOPE} Updated {updated} (UTC).</p>
  <dl>{totals}</dl>
  <h2>Repositories by primary language</h2>
  <table>
    <thead><tr><th scope="col">Language</th><th scope="col">Repositories</th></tr></thead>
    <tbody>{rows}</tbody>
  </table>
</main>
</html>
""",
        encoding="utf-8",
    )


def main():
    now = datetime.now(UTC)
    updated = now.strftime("%d %b %Y")
    metrics, languages = summarize(list(public_repositories()), now)
    OUTPUT.mkdir(exist_ok=True)
    render_chart(OUTPUT / "dashboard.png", metrics, languages, updated)
    render_text(OUTPUT / "index.html", metrics, languages, updated)


if __name__ == "__main__":
    main()
