from __future__ import annotations

from datetime import datetime, timedelta, timezone
from html import escape
from pathlib import Path
from urllib.parse import urlparse
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError
import json
import os
import re
import subprocess

from apply_csp import inject_meta
from common import (
    ROOT,
    SITE,
    SEMVER_RE,
    case_output,
    case_url,
    env_int,
    expected_environment,
    insert_before_head_end,
    load_projects,
    png_dimensions,
    project_image,
    selected_projects,
)
from render_changelog import render_page as render_changelog

FACT_LABELS = {
    "zh": {"role": "角色", "scope": "範圍", "status": "狀態", "stack": "技術", "year": "年份"},
    "en": {"role": "Role", "scope": "Scope", "status": "Status", "stack": "Stack", "year": "Year"},
}
LOCALES = ("zh", "en")


def _set_attribute(tag: str, name: str, value: str) -> str:
    pattern = re.compile(
        rf'\s{re.escape(name)}\s*=\s*(?:"[^"]*"|\'[^\']*\'|[^\s>]+)',
        re.IGNORECASE,
    )
    replacement = f' {name}="{escape(value, quote=True)}"'
    if pattern.search(tag):
        return pattern.sub(replacement, tag, count=1)
    if tag.endswith("/>"):
        return tag[:-2] + replacement + "/>"
    return tag[:-1] + replacement + ">"


def localized(value: object, locale: str) -> str:
    if isinstance(value, dict):
        result = value.get(locale)
        if isinstance(result, str) and result.strip():
            return result.strip()
    if isinstance(value, str) and value.strip():
        return value.strip()
    raise RuntimeError(f"missing localized case-study value for {locale}: {value!r}")


def facts_html(project: dict, locale: str, year: str) -> str:
    facts = project.get("case_facts")
    if not isinstance(facts, dict):
        raise RuntimeError(f"case_facts missing for {project['slug']}")
    labels = FACT_LABELS[locale]
    values = {key: localized(facts.get(key), locale) for key in ("role", "scope", "status", "stack")}
    values["year"] = year
    items = "".join(
        f'<div><dt>{escape(labels[key])}</dt><dd>{escape(values[key])}</dd></div>'
        for key in ("role", "scope", "status", "stack", "year")
    )
    return f'<div class="case-facts" data-case-facts="{escape(project["slug"], quote=True)}"><dl>{items}</dl></div>'


def render_case_facts(text: str, project: dict, locale: str, year: str) -> str:
    text = re.sub(r'<div class="case-facts"[^>]*>.*?</dl></div>', '', text, flags=re.I | re.S)
    header_end = text.find("</header>")
    if header_end < 0:
        raise RuntimeError(f"case header missing: {project['slug']} ({locale})")
    return text[:header_end] + facts_html(project, locale, year) + text[header_end:]


def _require_bilingual(value: object, label: str) -> None:
    if not isinstance(value, dict):
        raise RuntimeError(f"{label} must be a bilingual object")
    for locale in LOCALES:
        copy = value.get(locale)
        if not isinstance(copy, str) or not copy.strip():
            raise RuntimeError(f"{label} is missing {locale} copy")


def validate_data(data: dict, site: Path = SITE) -> dict:
    if not isinstance(data, dict):
        raise RuntimeError("data/projects.json must contain an object")
    for key in ("site_url", "project_year"):
        value = data.get(key)
        if not isinstance(value, str) or not value.strip():
            raise RuntimeError(f"data/projects.json is missing {key}")
    projects = data.get("projects")
    if not isinstance(projects, list) or not projects:
        raise RuntimeError("data/projects.json must contain a non-empty projects list")

    slugs: list[str] = []
    for index, project in enumerate(projects):
        if not isinstance(project, dict):
            raise RuntimeError(f"project entry {index} must be an object")
        slug = project.get("slug")
        if not isinstance(slug, str) or not slug.strip():
            raise RuntimeError(f"project entry {index} is missing a slug")
        slugs.append(slug)
    if len(slugs) != len(set(slugs)):
        raise RuntimeError("duplicate project slug in data/projects.json")

    selected = selected_projects({"projects": projects})
    orders = [project.get("order") for project in selected]
    if not all(isinstance(order, int) for order in orders):
        raise RuntimeError("every project order must be an integer")
    if orders != list(range(1, len(selected) + 1)):
        raise RuntimeError(f"selected project order must be contiguous from 1; got {orders}")

    for key in ("selected_title", "selected_heading"):
        _require_bilingual(data.get(key), f"homepage copy {key}")

    for project in projects:
        slug = project["slug"]
        for key in ("title", "card_description", "image_alt"):
            _require_bilingual(project.get(key), f"{slug}.{key}")
        tags = project.get("tags")
        if not isinstance(tags, dict):
            raise RuntimeError(f"{slug}.tags must be a bilingual object")
        lengths = []
        for locale in LOCALES:
            items = tags.get(locale)
            if not isinstance(items, list) or not items or not all(
                isinstance(item, str) and item.strip() for item in items
            ):
                raise RuntimeError(f"{slug}.tags.{locale} must be a non-empty list of strings")
            lengths.append(len(items))
        if len(set(lengths)) != 1:
            raise RuntimeError(f"{slug}.tags must have the same number of items in zh and en")

        page = project.get("case_page")
        if not isinstance(page, dict):
            raise RuntimeError(f"{slug}.case_page must be a bilingual object")
        for locale in LOCALES:
            localized_page = page.get(locale)
            if not isinstance(localized_page, dict):
                raise RuntimeError(f"{slug}.case_page is missing {locale} copy")
            for key in ("title", "description", "og_title", "og_description"):
                value = localized_page.get(key)
                if not isinstance(value, str) or not value.strip():
                    raise RuntimeError(f"{slug}.case_page.{locale}.{key} is missing copy")

        facts = project.get("case_facts")
        if not isinstance(facts, dict):
            raise RuntimeError(f"case_facts missing for {slug}")
        for key in ("role", "scope", "status", "stack"):
            if key not in facts:
                raise RuntimeError(f"case_facts missing {key} for {slug}")
            for locale in LOCALES:
                try:
                    localized(facts[key], locale)
                except RuntimeError as exc:
                    raise RuntimeError(f"case_facts incomplete for {slug}: {key} ({locale})") from exc

        for key in ("evidence", "demo_hint", "live_label"):
            if project.get(key) is not None:
                _require_bilingual(project[key], f"{slug}.{key}")
        visual = project.get("case_visual")
        if visual is not None:
            if not isinstance(visual, dict):
                raise RuntimeError(f"{slug}.case_visual must be an object")
            if visual.get("caption") is not None:
                _require_bilingual(visual["caption"], f"{slug}.case_visual.caption")
        for key in ("live", "repo"):
            if project.get(key) is not None and (not isinstance(project[key], str) or not project[key].strip()):
                raise RuntimeError(f"{slug}.{key} must be a non-empty string or null")

        if project.get("demo_hint") and not project.get("live"):
            raise RuntimeError(f"demo hint needs a live URL: {slug}")
        for locale in LOCALES:
            case_file = case_output(project, locale, site)
            if not case_file.exists():
                raise RuntimeError(f"missing case study for {slug} ({locale}): {case_file}")
    return data


def load_data(projects_path: Path | None = None, site: Path = SITE) -> dict:
    if projects_path is None:
        data = load_projects()
    else:
        data = json.loads(Path(projects_path).read_text(encoding="utf-8"))
    return validate_data(data, site)


def link_attrs(url: str) -> str:
    parsed = urlparse(url)
    if parsed.scheme in {"http", "https"}:
        return ' target="_blank" rel="noopener noreferrer"'
    return ""


def absolute_case(site_url: str, project: dict, locale: str) -> str:
    return site_url.rstrip("/") + case_url(project, locale)


def render_links(project: dict, locale: str, *, on_case_page: bool = False) -> str:
    links: list[str] = []
    if not on_case_page:
        case_label = "看 Case Study" if locale == "zh" else "Case Study"
        links.append(
            f'<a class="project-primary" href="{escape(case_url(project, locale), quote=True)}">{case_label}</a>'
        )

    external_specs: list[tuple[str, str]] = []
    if project.get("live"):
        external_specs.append((project["live"], project.get("live_label", {}).get(locale, "Live Demo ↗")))
    if project.get("repo"):
        external_specs.append((project["repo"], "GitHub ↗"))

    for index, (url, label) in enumerate(external_specs):
        cls = ""
        if on_case_page and index == 0:
            cls = ' class="button primary"'
        elif on_case_page:
            cls = ' class="button secondary"'
        links.append(f'<a{cls} href="{escape(url, quote=True)}"{link_attrs(url)}>{escape(label)}</a>')
    return "".join(links)


def render_copy_button(project: dict, locale: str, site_url: str) -> str:
    label = "複製作品連結" if locale == "zh" else "Copy project link"
    url = absolute_case(site_url, project, locale)
    return (
        f'<button type="button" class="copy-project-link" '
        f'data-copy-url="{escape(url, quote=True)}" '
        f'aria-label="{escape(label + "：" + project["title"][locale], quote=True)}" aria-live="polite">'
        f'{escape(label)}</button>'
    )


def render_selected_card(project: dict, locale: str, site_url: str) -> str:
    prefix = "../" if locale == "en" else ""
    classes = "project-card featured" if project.get("featured") else "project-card"
    badge = project.get("badge")
    badge_html = f'<span class="project-badge">{escape(badge)}</span>' if badge else ""
    tags = "".join(f"<li>{escape(tag)}</li>" for tag in project["tags"][locale])
    hint = project.get("demo_hint", {}).get(locale)
    hint_html = f'<p class="project-demo-hint">{escape(hint)}</p>' if hint else ""
    evidence = project.get("evidence", {}).get(locale)
    evidence_label = "作品亮點" if locale == "zh" else "Highlights"
    evidence_html = (
        f'<p class="project-evidence"><strong>{escape(evidence_label)}：</strong>{escape(evidence)}</p>'
        if evidence else ""
    )
    media_html = (
        f'<div class="project-media"><img src="{prefix}assets/projects/{escape(project_image(project), quote=True)}" '
        f'alt="{escape(project["image_alt"][locale], quote=True)}" loading="lazy" decoding="async"></div>'
    )
    topline_html = f'<div class="project-topline"><span class="project-number">{project["order"]:02d}</span>{badge_html}</div>'
    body_html = (
        f'<h3>{escape(project["title"][locale])}</h3>'
        f'<p>{escape(project["card_description"][locale])}</p>'
        f'{evidence_html}{hint_html}'
    )
    # Flagship cards (with evidence copy) lead with what was built and how to
    # verify it; the image follows the text instead of preceding it.
    content_html = topline_html + body_html + media_html if evidence else media_html + topline_html + body_html
    return (
        f'<article class="{classes}" data-project="{escape(project["slug"], quote=True)}">'
        f'{content_html}'
        f'<ul class="tags">{tags}</ul>'
        f'<div class="project-links">{render_links(project, locale)}{render_copy_button(project, locale, site_url)}</div>'
        "</article>"
    )


def render_selected_section(data: dict, locale: str, selected: list[dict]) -> str:
    cards = "".join(render_selected_card(project, locale, data["site_url"]) for project in selected)
    title, detail, action = (
        ("想聊聊合作？", "研究合作、實習或系統開發，都歡迎聯絡我。", "聯絡我")
        if locale == "zh" else
        ("Interested in working together?", "Open to research, internships, and development projects.", "Get in touch")
    )
    return (
        '<section class="section shell" id="projects">'
        '<div class="section-heading"><p class="section-index">01 / SELECTED WORK</p><div>'
        f'<h2>{escape(data["selected_title"][locale])}</h2>'
        f'<p>{escape(data["selected_heading"][locale])}</p>'
        '</div></div>'
        f'<div class="projects-grid">{cards}</div>'
        '<div class="project-cta"><div>'
        f'<h3>{escape(title)}</h3><p>{escape(detail)}</p>'
        '</div><a class="button primary" href="#contact">'
        f'{escape(action)}</a></div>'
        '</section>'
    )


def render_timeline_item(item: dict, locale: str) -> str:
    detail = escape(localized(item["detail"], locale))
    link = item.get("link")
    if link:
        detail += (
            f' <a class="evidence-link" href="{escape(link["url"], quote=True)}" '
            'target="_blank" rel="noopener noreferrer">'
            f'{escape(localized(link["label"], locale))}</a>'
        )
    return (
        '<div class="timeline-item">'
        f'<time>{escape(localized(item["date"], locale))}</time>'
        f'<div><strong>{escape(localized(item["title"], locale))}</strong>'
        f'<span>{detail}</span></div></div>'
    )


def render_timeline_groups(groups: list[dict], locale: str) -> str:
    return "".join(
        '<div class="achievement-group">'
        f'<h3>{escape(localized(group["heading"], locale))}</h3>'
        f'<div class="timeline">{"".join(render_timeline_item(item, locale) for item in group["items"])}</div>'
        '</div>'
        for group in groups if group["items"]
    )


def render_timeline(groups: list[dict], locale: str) -> str:
    # One list for every viewport: featured (recent, technical) achievements
    # stay visible; the complete remaining record folds into a disclosure.
    featured_groups = [
        {**group, "items": [item for item in group["items"] if item.get("featured")]}
        for group in groups
    ]
    featured_count = sum(len(group["items"]) for group in featured_groups)
    if featured_count == 0:
        raise RuntimeError("expected at least one featured achievement")
    remaining = [
        {**group, "items": [item for item in group["items"] if not item.get("featured")]}
        for group in groups
    ]
    remaining_count = sum(len(group["items"]) for group in remaining)
    more_label = (
        f"查看其餘 {remaining_count} 筆事蹟" if locale == "zh"
        else f"View {remaining_count} more achievements"
    )
    return (
        render_timeline_groups(featured_groups, locale)
        + '<details class="achievements-more">'
        f'<summary>{escape(more_label)}</summary>'
        f'<div class="achievements-more-content">{render_timeline_groups(remaining, locale)}</div>'
        '</details>'
    )


def render_timeline_section(text: str, locale: str) -> str:
    timeline_path = ROOT / "data" / "timeline.json"
    groups = json.loads(timeline_path.read_text(encoding="utf-8"))["groups"]
    generated = render_timeline(groups, locale)
    if "<!-- timeline-items -->" in text:
        return text.replace("<!-- timeline-items -->", generated, 1)
    pattern = r'<div class="achievement-group">.*?(?=</section>)'
    if re.search(pattern, text, flags=re.S):
        return re.sub(pattern, generated, text, count=1, flags=re.S)
    raise RuntimeError(f"timeline section placeholder missing for {locale}")


def replace_section(text: str, section_id: str, rendered: str) -> str:
    pattern = rf'<section\s+class="section shell"\s+id="{re.escape(section_id)}">.*?</section>'
    if not re.search(pattern, text, flags=re.S):
        raise RuntimeError(f"homepage section not found: {section_id}")
    return re.sub(pattern, rendered, text, count=1, flags=re.S)


def home_schema(data: dict, locale: str, selected: list[dict]) -> str:
    site_url = data["site_url"].rstrip("/")
    home = site_url + ("/en/" if locale == "en" else "/")
    language = "en" if locale == "en" else "zh-Hant-TW"
    graph = [
        {
            "@type": "Person",
            "@id": site_url + "/#person",
            "name": "Yu",
            "url": site_url + "/",
            "sameAs": ["https://github.com/yoya9933"],
            "knowsAbout": [
                "Engineering Data",
                "Data Analysis",
                "Artificial Intelligence",
                "Full-stack Web Development",
                "Operations Automation",
            ],
        },
        {
            "@type": "WebSite",
            "@id": home + "#website",
            "url": home,
            "name": "Yu | Engineering × Data × AI Portfolio" if locale == "en" else "Yu｜Engineering × Data × AI Portfolio",
            "inLanguage": language,
            "author": {"@id": site_url + "/#person"},
        },
        {
            "@type": "ItemList",
            "name": "Selected Projects",
            "itemListElement": [
                {
                    "@type": "ListItem",
                    "position": project["order"],
                    "url": absolute_case(site_url, project, locale),
                    "name": project["title"][locale],
                }
                for project in selected
            ],
        },
    ]
    return '<script type="application/ld+json">' + json.dumps(
        {"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, separators=(",", ":")
    ) + '</script>'


def replace_home_schema(text: str, schema: str) -> str:
    pattern = r'<script type="application/ld\+json">.*?</script>'
    if re.search(pattern, text, flags=re.S):
        return re.sub(pattern, schema, text, count=1, flags=re.S)
    return insert_before_head_end(text, schema)


def render_home_text(text: str, data: dict, locale: str) -> str:
    selected = selected_projects(data)
    text = render_timeline_section(text, locale)
    text = replace_section(text, "projects", render_selected_section(data, locale, selected))
    return replace_home_schema(text, home_schema(data, locale, selected))


def render_home(path: Path, data: dict, locale: str) -> None:
    path.write_text(render_home_text(path.read_text(encoding="utf-8"), data, locale), encoding="utf-8")


def update_case_visual(text: str, project: dict, locale: str, site_url: str) -> str:
    visual = project.get("case_visual")
    if not visual:
        return text

    og_url = f'{site_url.rstrip("/")}/assets/projects/{project["slug"]}.png'
    text = re.sub(
        r'(<meta\s+property="og:image"\s+content=")[^"]*(")',
        lambda match: match.group(1) + escape(og_url, quote=True) + match.group(2),
        text,
        count=1,
        flags=re.I,
    )

    asset = project_image(project)
    prefix = "../../../" if locale == "en" else "../../"
    replacement_src = f'{prefix}assets/projects/{asset}'
    figure_pattern = r'(<figure\s+class="case-shot"[^>]*>.*?<img\b)([^>]*)(>)(.*?</figure>)'
    match = re.search(figure_pattern, text, flags=re.I | re.S)
    if not match:
        return text

    attrs = match.group(2)
    attrs = re.sub(r'\s+src="[^"]*"', f' src="{escape(replacement_src, quote=True)}"', attrs, count=1)
    alt = project["image_alt"][locale]
    if re.search(r'\s+alt="[^"]*"', attrs):
        attrs = re.sub(r'\s+alt="[^"]*"', f' alt="{escape(alt, quote=True)}"', attrs, count=1)
    else:
        attrs += f' alt="{escape(alt, quote=True)}"'
    figure = match.group(1) + attrs + match.group(3) + match.group(4)
    caption = visual.get("caption", {}).get(locale)
    if caption:
        figure = re.sub(r'<figcaption>.*?</figcaption>', f'<figcaption>{escape(caption)}</figcaption>', figure, count=1, flags=re.S)
    return text[:match.start()] + figure + text[match.end():]


def render_case_actions_text(text: str, project: dict, locale: str, data: dict) -> str:
    actions = (
        f'<div class="case-actions" data-project-actions="{escape(project["slug"], quote=True)}">'
        f'{render_links(project, locale, on_case_page=True)}'
        f'{render_copy_button(project, locale, data["site_url"])}</div>'
    )
    pattern = r'<div class="case-actions"[^>]*>.*?</div>'
    if re.search(pattern, text, flags=re.S):
        text = re.sub(pattern, actions, text, count=1, flags=re.S)
    else:
        text = text.replace("</header>", actions + "</header>", 1)
    text = update_case_visual(text, project, locale, data["site_url"])
    return render_case_facts(text, project, locale, data["project_year"])


def render_case_pagination(project: dict, locale: str, projects: list[dict]) -> str:
    index = next(i for i, item in enumerate(projects) if item["slug"] == project["slug"])
    previous = projects[index - 1] if index > 0 else None
    following = projects[index + 1] if index + 1 < len(projects) else None
    labels = {
        "zh": ("← 上一篇作品", "下一篇作品 →", "作品上下篇導覽"),
        "en": ("← Previous project", "Next project →", "Project navigation"),
    }[locale]
    links = []
    for adjacent, direction, label in (
        (previous, "prev", labels[0]),
        (following, "next", labels[1]),
    ):
        if adjacent is None:
            continue
        links.append(
            f'<a class="case-pagination-link case-pagination-link--{direction}" '
            f'href="{escape(case_url(adjacent, locale), quote=True)}">'
            f'<span class="case-pagination-caption">{escape(label)}</span>'
            f'<strong>{escape(adjacent["title"][locale])}</strong></a>'
        )
    if not links:
        return ""
    return (
        f'<nav class="case-pagination shell" aria-label="{escape(labels[2], quote=True)}">'
        + "".join(links)
        + f'<a class="case-pagination-back" href="{"/en/#projects" if locale == "en" else "/#projects"}">'
        + ("Back to all projects" if locale == "en" else "返回作品列表")
        + "</a></nav>"
    )


def render_case_page(project: dict, locale: str, data: dict) -> str:
    page = project["case_page"][locale]
    route = case_url(project, locale)
    asset_prefix = "../../../" if locale == "en" else "../../"
    home_url = "/en/#projects" if locale == "en" else "/#projects"
    locale_url = case_url(project, "zh" if locale == "en" else "en")
    back_label = "← Back to portfolio" if locale == "en" else "← 回到作品集"
    locale_label = "中文" if locale == "en" else "EN"
    lang = "en" if locale == "en" else "zh-Hant-TW"
    site_url = data["site_url"].rstrip("/")
    canonical = site_url + route
    zh_canonical = site_url + case_url(project, "zh")
    en_canonical = site_url + case_url(project, "en")
    og_image = site_url + f"/assets/projects/{project['slug']}.png"
    og_locale = "en_US" if locale == "en" else "zh_TW"
    fragment = ROOT / "data" / "case-studies" / f"{project['slug']}.{locale}.html"
    if not fragment.is_file():
        raise RuntimeError(f"case-study content missing: {fragment}")
    content = fragment.read_text(encoding="utf-8").strip()
    pagination = render_case_pagination(project, locale, selected_projects(data))
    return (
        '<!DOCTYPE html><html lang="' + escape(lang, quote=True) + '" data-theme="light"><head>'
        '<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
        '<meta name="theme-color" content="#f6f8ff">'
        f'<title>{escape(page["title"])}</title>'
        f'<meta name="description" content="{escape(page["description"], quote=True)}">'
        f'<link rel="canonical" href="{escape(canonical, quote=True)}">'
        f'<link rel="alternate" hreflang="zh-Hant" href="{escape(zh_canonical, quote=True)}">'
        f'<link rel="alternate" hreflang="en" href="{escape(en_canonical, quote=True)}">'
        f'<link rel="alternate" hreflang="x-default" href="{escape(zh_canonical, quote=True)}">'
        '<link rel="icon" href="/assets/favicon.svg" type="image/svg+xml">'
        '<meta property="og:type" content="article">'
        f'<meta property="og:locale" content="{og_locale}">'
        f'<meta property="og:title" content="{escape(page["og_title"], quote=True)}">'
        f'<meta property="og:description" content="{escape(page["og_description"], quote=True)}">'
        f'<meta property="og:url" content="{escape(canonical, quote=True)}">'
        f'<meta property="og:image" content="{escape(og_image, quote=True)}">'
        '<meta name="twitter:card" content="summary_large_image">'
        f'<meta name="twitter:title" content="{escape(page["og_title"], quote=True)}">'
        f'<meta name="twitter:description" content="{escape(page["og_description"], quote=True)}">'
        f'<meta name="twitter:image" content="{escape(og_image, quote=True)}">'
        f'<link rel="stylesheet" href="{asset_prefix}assets/styles.css">'
        f'</head><body class="case-page{" autovote-page" if project["slug"] == "autovote" else ""}">'
        f'<a class="skip-link" href="#main">{"Skip to main content" if locale == "en" else "跳到主要內容"}</a>'
        f'<nav class="case-nav shell"><a href="{home_url}">{back_label}</a>'
        f'<span class="toolbar"><a href="{locale_url}">{locale_label}</a></span></nav>'
        f'{content}{pagination}<script src="{asset_prefix}assets/main.js" defer></script></body></html>'
    )


def render_all(pages: dict[Path, str], data: dict) -> None:
    for rel, locale in (("index.html", "zh"), ("en/index.html", "en")):
        path = SITE / rel
        pages[path] = render_home_text(pages[path], data, locale)
    for project in data["projects"]:
        for locale in ("zh", "en"):
            path = case_output(project, locale)
            page = render_case_page(project, locale, data)
            pages[path] = render_case_actions_text(page, project, locale, data)
    render_sitemap(data)


def render_sitemap(data: dict) -> None:
    site_url = data["site_url"].rstrip("/")
    urls = [site_url + "/", site_url + "/en/", site_url + "/contact/", site_url + "/en/contact/", site_url + "/changelog/"]
    for project in selected_projects(data):
        urls.append(absolute_case(site_url, project, "zh"))
        urls.append(absolute_case(site_url, project, "en"))
    body = "\n".join(f"  <url><loc>{escape(url)}</loc></url>" for url in urls)
    sitemap = f'<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{body}\n</urlset>\n'
    (SITE / "sitemap.xml").write_text(sitemap, encoding="utf-8")


_PROJECT_DATA_CACHE: dict | None = None


def project_data() -> dict:
    global _PROJECT_DATA_CACHE
    if _PROJECT_DATA_CACHE is None:
        _PROJECT_DATA_CACHE = load_projects()
    return _PROJECT_DATA_CACHE


def project_dimensions(site: Path = SITE, data: dict | None = None) -> dict[str, tuple[int, int]]:
    projects = (project_data() if data is None else data)["projects"]
    result: dict[str, tuple[int, int]] = {}
    for project in projects:
        dimensions = png_dimensions(site / "assets" / "projects" / f"{project['slug']}.png")
        if dimensions:
            result[project["slug"]] = dimensions
    return result


def attr(text: str, name: str) -> str | None:
    match = re.search(rf'<meta\s+name="{re.escape(name)}"\s+content="([^"]*)"', text, re.I)
    return match.group(1) if match else None


def property_attr(text: str, name: str) -> str | None:
    match = re.search(rf'<meta\s+property="{re.escape(name)}"\s+content="([^"]*)"', text, re.I)
    return match.group(1) if match else None


def canonical(text: str) -> str | None:
    match = re.search(r'<link\s+rel="canonical"\s+href="([^"]+)"', text, re.I)
    return match.group(1) if match else None


def title(text: str) -> str:
    match = re.search(r'<title>(.*?)</title>', text, re.I | re.S)
    return re.sub(r'\s+', ' ', match.group(1)).strip() if match else "Yu Portfolio"


def description(text: str) -> str:
    return attr(text, "description") or "Engineering, data and AI portfolio by Yu."


def add_before_head_end(text: str, fragment: str) -> str:
    return insert_before_head_end(text, fragment)


def ensure_meta(text: str, key: str, value: str, *, prop: bool = False) -> str:
    kind = "property" if prop else "name"
    pattern = rf'<meta\s+{kind}="{re.escape(key)}"\s+content="[^"]*"[^>]*>'
    tag = f'<meta {kind}="{key}" content="{escape(value, quote=True)}">'
    if re.search(pattern, text, re.I):
        return re.sub(pattern, tag, text, count=1, flags=re.I)
    return add_before_head_end(text, tag)


def ensure_link(text: str, rel: str, href: str, extra: str = "") -> str:
    tag = f'<link rel="{escape(rel, quote=True)}" href="{escape(href, quote=True)}"{extra}>'
    pattern = rf'<link\s+rel="{re.escape(rel)}"[^>]*>'
    if re.search(pattern, text, re.I):
        return re.sub(pattern, tag, text, count=1, flags=re.I)
    return add_before_head_end(text, tag)


def ensure_hreflang(
    text: str,
    path: Path,
    url: str,
    *,
    site: Path = SITE,
    data: dict | None = None,
) -> str:
    rel = path.relative_to(site).as_posix()
    if rel.startswith("en/"):
        zh_rel, en_rel = rel[3:], rel
    else:
        zh_rel, en_rel = rel, f"en/{rel}"
    zh_path = site / zh_rel
    en_path = site / en_rel
    if not zh_path.is_file() or not en_path.is_file():
        zh_url = url.replace("/en/", "/") if "/en/" in url else url
        return ensure_alternate(text, "x-default", zh_url)

    site_url = (project_data() if data is None else data)["site_url"].rstrip("/")
    route = url[len(site_url):] if url.startswith(site_url) else "/"
    if route.startswith("/en/"):
        zh_route, en_route = "/" + route[4:], route
    elif route == "/en/":
        zh_route, en_route = "/", route
    elif route in {"", "/"}:
        zh_route, en_route = "/", "/en/"
    else:
        zh_route, en_route = route, "/en" + route
    text = ensure_alternate(text, "zh-Hant", site_url + zh_route)
    text = ensure_alternate(text, "en", site_url + en_route)
    return ensure_alternate(text, "x-default", site_url + zh_route)


def ensure_alternate(text: str, locale: str, href: str) -> str:
    tag = f'<link rel="alternate" hreflang="{locale}" href="{escape(href, quote=True)}">'
    pattern = rf'<link\s+rel="alternate"\s+hreflang="{re.escape(locale)}"[^>]*>'
    if re.search(pattern, text, flags=re.I):
        return re.sub(pattern, tag, text, count=1, flags=re.I)
    return add_before_head_end(text, tag)


def harden_blank_links(text: str) -> str:
    def repl(match: re.Match[str]) -> str:
        tag = match.group(0)
        if re.search(r'\brel=', tag, re.I):
            rel_match = re.search(r'rel="([^"]*)"', tag, re.I)
            current = rel_match.group(1).split() if rel_match else []
            for token in ("noopener", "noreferrer"):
                if token not in current:
                    current.append(token)
            return re.sub(r'rel="[^"]*"', f'rel="{" ".join(current)}"', tag, count=1, flags=re.I)
        return tag[:-1] + ' rel="noopener noreferrer">'
    return re.sub(r'<a\b[^>]*target="_blank"[^>]*>', repl, text, flags=re.I)


def ensure_accessibility(text: str) -> str:
    lang = "en" if re.search(r'<html[^>]+lang="en', text, re.I) else "zh"
    label = "Skip to main content" if lang == "en" else "跳到主要內容"
    if 'class="skip-link"' not in text:
        text = re.sub(r'(<body\b[^>]*>)', rf'\1<a class="skip-link" href="#main">{label}</a>', text, count=1, flags=re.I)

    def add_main_id(match: re.Match[str]) -> str:
        tag = match.group(0)
        if re.search(r'\bid\s*=\s*["\']main["\']', tag, re.I):
            return tag
        return _set_attribute(tag, "id", "main")

    return re.sub(r'<main\b[^>]*>', add_main_id, text, count=1, flags=re.I)


def ensure_image_dimensions(text: str, dimensions: dict[str, tuple[int, int]] | None = None) -> str:
    dims = project_dimensions() if dimensions is None else dimensions

    def repl(match: re.Match[str]) -> str:
        tag = match.group(0)
        src_match = re.search(r'src="[^"]*assets/projects/([^/".]+)\.(?:webp|png|svg)"', tag, re.I)
        slug = src_match.group(1) if src_match else ""
        width, height = dims.get(slug, (1200, 720))
        tag = _set_attribute(tag, "width", str(width))
        tag = _set_attribute(tag, "height", str(height))
        return _set_attribute(tag, "decoding", "async")
    return re.sub(r'<img\b[^>]+src="[^"]*assets/projects/[^"]+"[^>]*>', repl, text, flags=re.I)


def project_by_rel(data: dict | None = None) -> dict[str, tuple[dict, str]]:
    projects = (project_data() if data is None else data)["projects"]
    result: dict[str, tuple[dict, str]] = {}
    for project in projects:
        result[f"projects/{project['slug']}/index.html"] = (project, "zh")
        result[f"en/projects/{project['slug']}/index.html"] = (project, "en")
    return result


def project_schema(rel: str, text: str, url: str, data: dict | None = None) -> str | None:
    entry = project_by_rel(data).get(rel)
    if not entry:
        return None
    project, locale = entry
    lang = "en" if locale == "en" else "zh-Hant-TW"
    home = "https://yoya9933.page/en/" if locale == "en" else "https://yoya9933.page/"
    work: dict = {
        "@type": "CreativeWork",
        "name": project["title"][locale],
        "url": url,
        "description": description(text),
        "inLanguage": lang,
        "author": {"@type": "Person", "name": "Yu", "url": "https://yoya9933.page/"},
    }
    if project.get("repo"):
        work["codeRepository"] = project["repo"]
    if project.get("live"):
        work["sameAs"] = [project["live"]]

    data = {
        "@context": "https://schema.org",
        "@graph": [
            work,
            {
                "@type": "BreadcrumbList",
                "itemListElement": [
                    {"@type": "ListItem", "position": 1, "name": "Portfolio", "item": home},
                    {"@type": "ListItem", "position": 2, "name": project["title"][locale], "item": url},
                ],
            },
        ],
    }
    return '<script type="application/ld+json">' + json.dumps(data, ensure_ascii=False, separators=(",", ":")) + '</script>'


def contact_schema(rel: str, text: str, url: str, data: dict | None = None) -> str | None:
    if rel not in {"contact/index.html", "en/contact/index.html"}:
        return None
    locale = "en" if rel.startswith("en/") else "zh"
    site_url = ((project_data() if data is None else data).get("site_url") or SITE_URL).rstrip("/")
    payload = {
        "@context": "https://schema.org",
        "@type": "ContactPage",
        "name": title(text),
        "url": url,
        "description": description(text),
        "inLanguage": "en" if locale == "en" else "zh-Hant-TW",
        "isPartOf": {
            "@type": "WebSite",
            "url": site_url + ("/en/" if locale == "en" else "/"),
            "name": "Yu | Engineering × Data × AI Portfolio" if locale == "en" else "Yu｜Engineering × Data × AI Portfolio",
        },
    }
    return '<script type="application/ld+json">' + json.dumps(payload, ensure_ascii=False, separators=(",", ":")) + '</script>'


def transform(
    path: Path,
    text: str,
    *,
    data: dict | None = None,
    dimensions: dict[str, tuple[int, int]] | None = None,
    site: Path = SITE,
) -> str:
    rel = path.relative_to(site).as_posix()
    if rel == "404.html":
        return ensure_accessibility(harden_blank_links(text))

    url = canonical(text)
    if url:
        is_en = rel.startswith("en/") or rel == "en/index.html"
        locale = "en_US" if is_en else "zh_TW"
        og_title = property_attr(text, "og:title") or title(text)
        og_desc = property_attr(text, "og:description") or description(text)
        og_image = property_attr(text, "og:image") or "https://yoya9933.page/assets/og-image.png"
        text = ensure_meta(text, "og:title", og_title, prop=True)
        text = ensure_meta(text, "og:description", og_desc, prop=True)
        text = ensure_meta(text, "og:image", og_image, prop=True)
        text = ensure_meta(text, "og:url", url, prop=True)
        text = ensure_meta(text, "og:locale", locale, prop=True)
        text = ensure_meta(text, "twitter:card", "summary_large_image")
        text = ensure_meta(text, "twitter:title", og_title)
        text = ensure_meta(text, "twitter:description", og_desc)
        text = ensure_meta(text, "twitter:image", og_image)
        text = ensure_hreflang(text, path, url, site=site, data=data)
        schema = project_schema(rel, text, url, data) or contact_schema(rel, text, url, data)
        if schema and '"@type":"CreativeWork"' not in text and '"@type":"ContactPage"' not in text:
            text = add_before_head_end(text, schema)
        if rel in {"index.html", "en/index.html"}:
            text = ensure_meta(text, "author", "Yu")
            text = ensure_meta(text, "robots", "index,follow")
            text = ensure_meta(text, "og:locale", "en_US" if rel == "en/index.html" else "zh_TW", prop=True)
            text = ensure_meta(text, "og:image:type", "image/png", prop=True)
            text = ensure_meta(text, "og:image:width", "1200", prop=True)
            text = ensure_meta(text, "og:image:height", "630", prop=True)
            text = ensure_link(text, "apple-touch-icon", "/assets/apple-touch-icon.png", ' sizes="180x180"')
            text = ensure_link(text, "manifest", "/site.webmanifest")

    text = ensure_accessibility(text)
    text = harden_blank_links(text)
    text = ensure_image_dimensions(text, dimensions)
    return text


VERSION_FILE = ROOT / "VERSION"
REPOSITORY = "https://github.com/yoya9933/yoya9933.github.io"
SITE_URL = "https://yoya9933.page"
try:
    BUILD_TIMEZONE = ZoneInfo("Asia/Taipei")
except ZoneInfoNotFoundError:
    BUILD_TIMEZONE = timezone(timedelta(hours=8), "Asia/Taipei")
ASSET_REF_RE = re.compile(
    r'(?P<prefix>\b(?:href|src)=")(?P<url>[^"?#]+\.(?:css|js))(?P<query>\?[^"#]*)?(?P<fragment>#[^"]*)?(?P<suffix>")',
    re.I,
)


def read_version() -> str:
    version = VERSION_FILE.read_text(encoding="utf-8").strip()
    if not SEMVER_RE.fullmatch(version):
        raise RuntimeError(f"VERSION is not valid SemVer: {version!r}")
    return version


def read_commit() -> str:
    candidate = os.environ.get("GITHUB_SHA", "").strip().lower()
    if re.fullmatch(r"[0-9a-f]{40}", candidate):
        return candidate
    try:
        candidate = subprocess.check_output(
            ["git", "rev-parse", "HEAD"], cwd=ROOT, text=True, stderr=subprocess.DEVNULL
        ).strip().lower()
    except (OSError, subprocess.CalledProcessError):
        return "local"
    return candidate if re.fullmatch(r"[0-9a-f]{40}", candidate) else "local"


def build_environment() -> str:
    return expected_environment()


def ensure_version_meta(text: str, version: str) -> str:
    tag = f'<meta name="application-version" content="{escape(version, quote=True)}">'
    pattern = r'<meta\s+name="application-version"\s+content="[^"]*"[^>]*>'
    if re.search(pattern, text, flags=re.I):
        return re.sub(pattern, tag, text, count=1, flags=re.I)
    return insert_before_head_end(text, tag)


def version_asset_refs(text: str, version: str) -> str:
    def replace(match: re.Match[str]) -> str:
        url = match.group("url")
        if url.startswith(("http://", "https://", "//", "data:")):
            return match.group(0)
        fragment = match.group("fragment") or ""
        return f'{match.group("prefix")}{url}?v={escape(version, quote=True)}{fragment}{match.group("suffix")}'

    return ASSET_REF_RE.sub(replace, text)


SITE_VERSION_RE = re.compile(
    r'<span\b[^>]*\bclass\s*=\s*["\'][^"\']*\bsite-version\b[^"\']*["\'][^>]*>',
    re.IGNORECASE,
)
SPAN_TAG_RE = re.compile(r'<span\b[^>]*>|</span\s*>', re.IGNORECASE)


def strip_site_version(text: str) -> str:
    while True:
        match = SITE_VERSION_RE.search(text)
        if not match:
            return text
        depth = 0
        end = None
        for tag in SPAN_TAG_RE.finditer(text, match.start()):
            depth += -1 if tag.group(0).startswith("</") else 1
            if depth == 0:
                end = tag.end()
                break
        if end is None:
            return text
        text = text[: match.start()] + text[end:]


def footer_version(version: str, commit: str, locale: str = "zh") -> str:
    changelog_url = "/changelog/"
    if commit == "local":
        commit_url = REPOSITORY
        commit_label = "local"
    else:
        commit_url = f"{REPOSITORY}/commit/{commit}"
        commit_label = commit[:7]
    label = "Website version" if locale == "en" else "網站版本"
    return (
        f'<span class="site-version" role="group" aria-label="{label}">'
        f'<a href="{changelog_url}">v{escape(version)}</a>'
        '<span aria-hidden="true">·</span>'
        f'<a href="{commit_url}" target="_blank" rel="noopener noreferrer">{escape(commit_label)}</a>'
        '</span>'
    )


def inject_footer(text: str, version: str, commit: str) -> str:
    text = strip_site_version(text)
    marker = "</div></footer>"
    if marker not in text:
        return text
    locale = "en" if re.search(r'<html\b[^>]*\blang\s*=\s*["\']en\b', text, re.I) else "zh"
    return text.replace(marker, footer_version(version, commit, locale) + marker, 1)


def build_payload() -> tuple[str, str, dict[str, object]]:
    version = read_version()
    commit = read_commit()
    build_time = datetime.now(BUILD_TIMEZONE).isoformat(timespec="seconds")
    environment = build_environment()
    run_id = env_int("GITHUB_RUN_ID")
    run_number = env_int("GITHUB_RUN_NUMBER")
    repository_slug = os.environ.get("GITHUB_REPOSITORY", "").strip()
    workflow_run = (
        f"https://github.com/{repository_slug}/actions/runs/{run_id}"
        if repository_slug and run_id is not None
        else None
    )

    payload = {
        "version": version,
        "commit": commit,
        "build_time": build_time,
        "environment": environment,
        "ref": os.environ.get("GITHUB_REF") or None,
        "workflow": os.environ.get("GITHUB_WORKFLOW") or None,
        "run_id": run_id,
        "run_number": run_number,
        "workflow_run": workflow_run,
        "repository": REPOSITORY,
        "changelog": f"{SITE_URL}/changelog/",
        "source_changelog": f"{REPOSITORY}/blob/main/CHANGELOG.md",
        "release": f"{REPOSITORY}/releases/tag/v{version}",
        "commit_url": REPOSITORY if commit == "local" else f"{REPOSITORY}/commit/{commit}",
    }
    return version, commit, payload


def transform_html(text: str, path: Path, version: str, commit: str) -> str:
    text = ensure_version_meta(text, version)
    text = version_asset_refs(text, version)
    if path.relative_to(SITE).as_posix() in {"index.html", "en/index.html"}:
        text = inject_footer(text, version, commit)
    return text


def main() -> None:
    pages: dict[Path, str] = {
        path: path.read_text(encoding="utf-8")
        for path in sorted(SITE.rglob("*.html"))
    }
    if not pages:
        raise RuntimeError("no staged HTML pages found")

    data = load_data()
    render_all(pages, data)
    changelog_path, changelog_html, changelog_count = render_changelog()
    pages[changelog_path] = changelog_html

    version, commit, version_info = build_payload()
    dimensions = project_dimensions(SITE, data)
    for path, text in pages.items():
        text = transform(path, text, data=data, dimensions=dimensions, site=SITE)
        text = transform_html(text, path, version, commit)
        pages[path] = inject_meta(text)

    for path, text in pages.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    (SITE / "version.json").write_text(
        json.dumps(version_info, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )

    print(f"Rendered {len(data['projects'])} projects and {changelog_count} changelog releases")
    print(f"Rendered and hardened {len(pages)} HTML pages in a single write pass")
    print(
        f"Rendered website version v{version} ({commit[:7] if commit != 'local' else 'local'}) "
        f"for {version_info['environment']} at {version_info['build_time']}"
    )



if __name__ == "__main__":
    main()
