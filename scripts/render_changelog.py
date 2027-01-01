from __future__ import annotations

from html import escape
from pathlib import Path
import json
import re
import sys

from common import ROOT, SITE, SEMVER_RE

CHANGELOG = ROOT / "CHANGELOG.md"
VERSION_FILE = ROOT / "VERSION"
REPOSITORY = "https://github.com/yoya9933/yoya9933.github.io"
SITE_URL = "https://yoya9933.page"

HEADER_RE = re.compile(r"^##\s+v(?P<version>\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?)\s+[—-]\s+(?P<date>\d{4}-\d{2}-\d{2})\s*$")


def inline(text: str) -> str:
    escaped = escape(text)
    escaped = re.sub(r"`([^`]+)`", r"<code>\1</code>", escaped)
    return escaped


def parse_releases() -> list[dict[str, object]]:
    lines = CHANGELOG.read_text(encoding="utf-8").splitlines()
    releases: list[dict[str, object]] = []
    current: dict[str, object] | None = None

    for raw in lines:
        line = raw.strip()
        match = HEADER_RE.match(line)
        if match:
            current = {
                "version": match.group("version"),
                "date": match.group("date"),
                "paragraphs": [],
                "items": [],
            }
            releases.append(current)
            continue
        if line.startswith("## "):
            raise RuntimeError(f"malformed release heading: {line}")
        if current is None or not line:
            continue
        if line.startswith("- "):
            current["items"].append(line[2:])
        elif not line.startswith("#"):
            current["paragraphs"].append(line)

    if not releases:
        raise RuntimeError("CHANGELOG.md does not contain any release headings")
    versions = [str(release["version"]) for release in releases]
    if len(versions) != len(set(versions)):
        raise RuntimeError("CHANGELOG.md contains duplicate release versions")
    return releases


def render_release(release: dict[str, object], previous_version: str | None) -> str:
    version = str(release["version"])
    date = str(release["date"])
    paragraphs = "".join(f"<p>{inline(str(text))}</p>" for text in release["paragraphs"])
    items = release["items"]
    bullet_html = ""
    if items:
        bullet_html = "<ul>" + "".join(f"<li>{inline(str(item))}</li>" for item in items) + "</ul>"

    release_url = f"{REPOSITORY}/releases/tag/v{version}"
    action_links = [
        f'<a href="{release_url}" target="_blank" rel="noopener noreferrer">GitHub Release ↗</a>'
    ]
    if previous_version:
        compare_url = f"{REPOSITORY}/compare/v{previous_version}...v{version}"
        action_links.append(
            f'<a href="{compare_url}" target="_blank" rel="noopener noreferrer">'
            f'Compare v{escape(previous_version)} → v{escape(version)} ↗</a>'
        )
    actions = '<p class="changelog-actions">' + '<span aria-hidden="true"> · </span>'.join(action_links) + "</p>"

    return (
        '<article class="case-card changelog-release">'
        f'<div class="changelog-release-head"><div><p class="eyebrow">RELEASE</p><h2>v{escape(version)}</h2></div>'
        f'<time datetime="{escape(date)}">{escape(date)}</time></div>'
        f"{paragraphs}{bullet_html}{actions}"
        "</article>"
    )


def release_notes() -> None:
    version = VERSION_FILE.read_text(encoding="utf-8").strip()
    if not SEMVER_RE.fullmatch(version):
        raise SystemExit(f"Invalid SemVer in VERSION: {version!r}")
    source = CHANGELOG.read_text(encoding="utf-8")
    pattern = re.compile(
        rf"^##\s+v{re.escape(version)}\s+[—-]\s+.+?\n(?P<body>.*?)(?=^##\s+v|\Z)",
        re.MULTILINE | re.DOTALL,
    )
    match = pattern.search(source)
    if not match:
        raise SystemExit(f"CHANGELOG.md has no section for v{version}")
    body = match.group("body").strip()
    if not body:
        raise SystemExit(f"CHANGELOG.md section for v{version} is empty")
    print(f"## Yu Portfolio v{version}\n")
    print(body)
    print(f"\nWebsite: https://yoya9933.page/\nChangelog: https://yoya9933.page/changelog/")


def render_page() -> tuple[Path, str, int]:
    releases = parse_releases()
    cards = "".join(
        render_release(
            release,
            str(releases[index + 1]["version"]) if index + 1 < len(releases) else None,
        )
        for index, release in enumerate(releases)
    )
    target = SITE / "changelog" / "index.html"
    page_url = f"{SITE_URL}/changelog/"
    schema = json.dumps(
        {
            "@context": "https://schema.org",
            "@type": "CollectionPage",
            "name": "更新紀錄｜Yu Portfolio",
            "url": page_url,
            "description": "Yu Portfolio 的正式網站版本、更新內容與 GitHub Release 紀錄。",
            "inLanguage": "zh-Hant-TW",
            "isPartOf": {"@type": "WebSite", "url": f"{SITE_URL}/", "name": "Yu｜Engineering × Data × AI Portfolio"},
        },
        ensure_ascii=False,
        separators=(",", ":"),
    )
    html = f'''<!DOCTYPE html><html lang="zh-Hant-TW" data-theme="light"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><meta name="theme-color" content="#f6f8ff"><title>更新紀錄｜Yu Portfolio</title><meta name="description" content="Yu Portfolio 的正式網站版本、更新內容與 GitHub Release 紀錄。"><link rel="canonical" href="{page_url}"><link rel="alternate" hreflang="x-default" href="{page_url}"><link rel="icon" href="../assets/favicon.svg"><meta property="og:type" content="website"><meta property="og:locale" content="zh_TW"><meta property="og:title" content="更新紀錄｜Yu Portfolio"><meta property="og:description" content="網站版本、更新內容與 GitHub Release 紀錄。"><meta property="og:url" content="{page_url}"><meta property="og:image" content="{SITE_URL}/assets/og-image.png"><meta name="twitter:card" content="summary_large_image"><meta name="twitter:title" content="更新紀錄｜Yu Portfolio"><meta name="twitter:description" content="網站版本、更新內容與 GitHub Release 紀錄。"><meta name="twitter:image" content="{SITE_URL}/assets/og-image.png"><script type="application/ld+json">{schema}</script><link rel="stylesheet" href="../assets/styles.css"></head><body class="case-page"><a class="skip-link" href="#main">跳到主要內容</a><nav class="case-nav shell"><a href="../">← 回首頁</a><span class="toolbar"><a href="{REPOSITORY}/blob/main/CHANGELOG.md" target="_blank" rel="noopener noreferrer">GitHub Changelog ↗</a></span></nav><header class="case-hero shell"><p class="eyebrow">CHANGELOG</p><h1>網站更新紀錄。</h1><p>每個正式版本都由 <code>VERSION</code>、<code>CHANGELOG.md</code>、Git tag 與 GitHub Release 對應；相鄰版本可直接查看 GitHub Compare。</p></header><main id="main" class="case-content shell"><section class="case-section"><div class="case-grid">{cards}</div></section></main><script src="../assets/main.js" defer></script></body></html>'''
    return target, html, len(releases)


def main() -> None:
    if "--release-notes" in sys.argv[1:]:
        release_notes()
        return
    target, html, count = render_page()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(html, encoding="utf-8")
    print(f"Rendered {count} changelog release(s)")


if __name__ == "__main__":
    main()
