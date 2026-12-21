import json
import os
from collections import Counter
from datetime import UTC, datetime, timedelta
from html import escape
from pathlib import Path
from shutil import copyfile
from string import Template
from urllib.parse import quote
from urllib.request import Request, urlopen

ACCOUNT = "Ajhon10"
ROOT = Path(__file__).resolve().parents[1]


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
            if (
                repo["visibility"] == "public"
                and not repo["fork"]
                and repo["name"].casefold() != ACCOUNT.casefold()
            ):
                yield repo
        if len(repositories) < 100:
            return
        page += 1


def render_languages(repositories):
    counts = Counter(repo["language"] or "" for repo in repositories)
    ordered = sorted(counts.items(), key=lambda item: (not item[0], -item[1], item[0].casefold()))
    max_count = max(counts.values(), default=1)
    return "\n".join(
        f'<li><button type="button" class="language" data-language="{escape(language)}" '
        f'aria-pressed="false" aria-controls="repository-list" disabled>'
        f'<span>{escape(language or "Unclassified")}</span>'
        f'<span class="language-count">{count}</span>'
        f'<meter min="0" max="{max_count}" value="{count}" aria-hidden="true"></meter>'
        "</button></li>"
        for language, count in ordered
    )


def render_repository(repo, cutoff, now):
    name = repo["name"]
    href = f"https://github.com/{ACCOUNT}/{quote(name, safe='')}"
    language = repo["language"] or ""
    pushed_at = repo["pushed_at"] or ""
    recent = False
    push_label = "No push recorded"
    if pushed_at:
        pushed = datetime.fromisoformat(pushed_at)
        recent = cutoff <= pushed <= now
        push_label = f'Pushed <time datetime="{escape(pushed_at)}">{pushed:%d %b %Y}</time>'
    description = f'<p>{escape(repo["description"])}</p>' if repo["description"] else ""
    return (
        f'<li class="repository" data-language="{escape(language)}" '
        f'data-recent="{str(recent).lower()}">'
        f'<h3><a href="{href}">{escape(name)}<span aria-hidden="true"> ↗</span></a></h3>'
        f'{description}<div class="repo-meta"><span>{escape(language or "Unclassified")}</span>'
        f'<span>{push_label}</span></div></li>'
    )


def main():
    now = datetime.now(UTC)
    cutoff = now - timedelta(days=30)
    repos = sorted(public_repositories(), key=lambda repo: repo["pushed_at"] or "", reverse=True)
    recent_count = sum(
        cutoff <= datetime.fromisoformat(repo["pushed_at"]) <= now
        for repo in repos
        if repo["pushed_at"]
    )
    language_count = len({repo["language"] for repo in repos if repo["language"]})
    source = ROOT / "dashboard"
    output = ROOT / "_site"
    output.mkdir(exist_ok=True)
    template = Template((source / "index.html").read_text(encoding="utf-8"))
    document = template.substitute(
        total=len(repos),
        recent_count=recent_count,
        language_count=language_count,
        updated_date=str(now.date()),
        updated_label=f"{now:%d %b %Y}",
        languages=render_languages(repos) or "<li>No languages to show.</li>",
        repositories="\n".join(render_repository(repo, cutoff, now) for repo in repos),
        empty_state="hidden" if repos else "",
    )
    (output / "index.html").write_text(document, encoding="utf-8")
    for asset in ("dashboard.css", "dashboard.js"):
        copyfile(source / asset, output / asset)


if __name__ == "__main__":
    main()
