from __future__ import annotations

from collections import Counter
from datetime import datetime
from html import escape
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import parse_qs, urlparse
import json
import os
import re
import sys

from common import ROOT, SITE, SEMVER_RE, case_output, case_url, env_int, expected_environment, load_projects, png_dimensions, project_image, selected_projects, webp_dimensions

DATA = load_projects()
PROJECTS = DATA["projects"]
SITE_URL_DEFAULT = "https://yoya9933.page"
VERSION = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
CHANGELOG_TEXT = (ROOT / "CHANGELOG.md").read_text(encoding="utf-8")
RELEASE_VERSIONS = re.findall(r"^##\s+v(\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?)\s+[—-]", CHANGELOG_TEXT, re.MULTILINE)

FORBIDDEN = (
    "your.name@example.com",
    "linkedin.com/in/your-id",
    "{{__TRUNK_ADDRESS__}}",
    "{{__TRUNK_WS_BASE__}}",
    "優選（冠軍）",
    "attendee-tokens.json",
    "attendees.generated.ts",
)

REQUIRED = [
    "index.html",
    "en/index.html",
    "contact/index.html",
    "en/contact/index.html",
    "changelog/index.html",
    "version.json",
    "robots.txt",
    "sitemap.xml",
    "demos/event-checkin/index.html",
    "demos/event-checkin/event-demo.css",
    "demos/event-checkin/event-demo.js",
    "assets/Yu_CV.pdf",
    "assets/styles.css",
    "assets/profile.webp",
    "assets/projects/shareholder-cms.png",
    "assets/projects/shareholder-cms.svg",
    "assets/projects/event-checkin.png",
    "assets/projects/ai-media-pipeline.png",
]
for project in PROJECTS:
    REQUIRED.extend([
        f"projects/{project['slug']}/index.html",
        f"en/projects/{project['slug']}/index.html",
        f"assets/projects/{project_image(project)}",
    ])


class RefParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.refs: list[tuple[str, str]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        data = dict(attrs)
        for attr in ("href", "src"):
            value = data.get(attr)
            if value:
                self.refs.append((attr, value))


class SeoParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.html_langs: list[str] = []
        self.titles: list[str] = []
        self.h1_count = 0
        self.descriptions: list[str] = []
        self.robots: list[str] = []
        self.canonicals: list[str] = []
        self.alternates: list[tuple[str, str]] = []
        self.og: dict[str, list[str]] = {}
        self.twitter: dict[str, list[str]] = {}
        self.json_ld: list[str] = []
        self._title_parts: list[str] | None = None
        self._json_ld_parts: list[str] | None = None

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        tag = tag.lower()
        data = {key.lower(): (value or "") for key, value in attrs}
        if tag == "html":
            self.html_langs.append(data.get("lang", "").strip())
        elif tag == "title":
            self._title_parts = []
        elif tag == "h1":
            self.h1_count += 1
        elif tag == "meta":
            name = data.get("name", "").strip().lower()
            prop = data.get("property", "").strip().lower()
            content = data.get("content", "").strip()
            if name == "description":
                self.descriptions.append(content)
            elif name == "robots":
                self.robots.append(content)
            elif name.startswith("twitter:"):
                self.twitter.setdefault(name, []).append(content)
            if prop.startswith("og:"):
                self.og.setdefault(prop, []).append(content)
        elif tag == "link":
            rels = {part.lower() for part in data.get("rel", "").split()}
            if "canonical" in rels:
                self.canonicals.append(data.get("href", "").strip())
            hreflang = data.get("hreflang", "").strip()
            if "alternate" in rels and hreflang:
                self.alternates.append((hreflang, data.get("href", "").strip()))
        elif tag == "script" and data.get("type", "").strip().lower() == "application/ld+json":
            self._json_ld_parts = []

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag == "title" and self._title_parts is not None:
            self.titles.append(" ".join("".join(self._title_parts).split()))
            self._title_parts = None
        elif tag == "script" and self._json_ld_parts is not None:
            self.json_ld.append("".join(self._json_ld_parts))
            self._json_ld_parts = None

    def handle_data(self, data: str) -> None:
        if self._title_parts is not None:
            self._title_parts.append(data)
        if self._json_ld_parts is not None:
            self._json_ld_parts.append(data)


def _json_ld_errors(block: str, rel: str, expect_en: bool) -> list[str]:
    errors: list[str] = []
    try:
        payload = json.loads(block)
    except json.JSONDecodeError as exc:
        return [f"{rel}: invalid JSON-LD: {exc}"]
    if not isinstance(payload, dict):
        return [f"{rel}: JSON-LD must be a JSON object"]
    context = payload.get("@context")
    if not isinstance(context, str) or not re.fullmatch(r"https?://schema\.org/?", context):
        errors.append(f"{rel}: JSON-LD @context must reference schema.org")
    if "@graph" in payload:
        nodes = payload["@graph"]
        if not isinstance(nodes, list) or not nodes:
            errors.append(f"{rel}: JSON-LD @graph must be a non-empty list")
            return errors
    else:
        nodes = [payload]
    for node in nodes:
        if not isinstance(node, dict) or not isinstance(node.get("@type"), str) or not node["@type"].strip():
            errors.append(f"{rel}: JSON-LD node is missing @type")
            continue
        if "@type" in node:
            for container in ("inLanguage",):
                language = node.get(container)
                if isinstance(language, str):
                    if expect_en and language != "en":
                        errors.append(f"{rel}: JSON-LD inLanguage {language!r} does not match en page")
                    elif not expect_en and not language.startswith("zh-Hant"):
                        errors.append(f"{rel}: JSON-LD inLanguage {language!r} does not match zh-Hant page")
    return errors


def _local_url_exists(site: Path, site_url: str, url: str) -> bool:
    parsed = urlparse(url)
    normalized = site_url.rstrip("/")
    if not url.startswith(normalized):
        return False
    path = parsed.path.lstrip("/")
    if not path:
        candidate = site / "index.html"
    else:
        candidate = site / path
        if url.endswith("/") or candidate.is_dir():
            candidate = candidate / "index.html"
    try:
        resolved = candidate.resolve()
    except OSError:
        return False
    return resolved.is_relative_to(site.resolve()) and resolved.is_file()


def _seo_pair_errors(
    site: Path,
    site_url: str,
    zh_rel: str,
    en_rel: str,
    zh_route: str,
    en_route: str,
    parsed_pages: dict[str, SeoParser],
) -> list[str]:
    errors: list[str] = []
    zh_path, en_path = site / zh_rel, site / en_rel
    if not zh_path.is_file() and not en_path.is_file():
        return errors
    if not zh_path.is_file() or not en_path.is_file():
        missing = zh_rel if not zh_path.is_file() else en_rel
        return [f"{missing}: missing bilingual counterpart page"]
    zh_url, en_url = site_url.rstrip("/") + zh_route, site_url.rstrip("/") + en_route
    zh_parser, en_parser = parsed_pages[zh_rel], parsed_pages[en_rel]
    for rel, parser, expected_url, lang_tag in (
        (zh_rel, zh_parser, zh_url, "zh-Hant"),
        (en_rel, en_parser, en_url, "en"),
    ):
        if parser.canonicals != [expected_url]:
            errors.append(f"{rel}: canonical must be {expected_url}")
        alternates = dict(parser.alternates)
        if alternates.get("zh-Hant") != zh_url:
            errors.append(f"{rel}: missing hreflang=zh-Hant link to {zh_url}")
        if alternates.get("en") != en_url:
            errors.append(f"{rel}: missing hreflang=en link to {en_url}")
        if alternates.get("x-default") != zh_url:
            errors.append(f"{rel}: missing hreflang=x-default link to {zh_url}")
        if not parser.html_langs:
            errors.append(f"{rel}: missing <html lang>")
        elif lang_tag == "en" and parser.html_langs[0] != "en":
            errors.append(f"{rel}: en page must declare <html lang=\"en\">")
        elif lang_tag == "zh-Hant" and not parser.html_langs[0].startswith("zh-Hant"):
            errors.append(f"{rel}: zh page must declare a zh-Hant <html lang>")
    zh_image = zh_parser.og.get("og:image", [])
    en_image = en_parser.og.get("og:image", [])
    if len(zh_image) == 1 and len(en_image) == 1 and zh_image[0] and zh_image[0] != en_image[0]:
        errors.append(f"{zh_rel}/{en_rel}: bilingual pages use different og:image values")
    if zh_parser.og.get("og:locale") != ["zh_TW"]:
        errors.append(f"{zh_rel}: og:locale must be zh_TW")
    if en_parser.og.get("og:locale") != ["en_US"]:
        errors.append(f"{en_rel}: og:locale must be en_US")
    return errors


def seo_errors(site: Path = SITE, data: dict | None = None) -> list[str]:
    errors: list[str] = []
    info = DATA if data is None else data
    site_url = str(info.get("site_url", SITE_URL_DEFAULT)).rstrip("/")
    expected_host = urlparse(site_url).netloc.lower()
    parsed_pages: dict[str, SeoParser] = {}
    seen_canonicals: dict[str, str] = {}

    for html in sorted(site.rglob("*.html")):
        rel = html.relative_to(site).as_posix()
        parser = SeoParser()
        parser.feed(html.read_text(encoding="utf-8"))
        parsed_pages[rel] = parser

        if len(parser.html_langs) != 1 or not parser.html_langs[0]:
            errors.append(f"{rel}: expected exactly one non-empty <html lang>")
        else:
            lang = parser.html_langs[0]
            if lang != "en" and not lang.startswith("zh-Hant"):
                errors.append(f"{rel}: unsupported <html lang>={lang!r}")
        if len(parser.titles) != 1 or not parser.titles[0]:
            errors.append(f"{rel}: expected exactly one non-empty <title>")
        if parser.h1_count != 1:
            errors.append(f"{rel}: expected exactly one <h1>, found {parser.h1_count}")

        if len(parser.canonicals) > 1:
            errors.append(f"{rel}: expected at most one canonical link, found {len(parser.canonicals)}")
        canonical = parser.canonicals[0] if len(parser.canonicals) == 1 else ""
        noindex = any("noindex" in value.lower() for value in parser.robots)
        if noindex:
            if canonical:
                errors.append(f"{rel}: noindex page must not declare a canonical URL")
            continue
        if not canonical:
            errors.append(f"{rel}: missing canonical link")
            continue
        parsed_canonical = urlparse(canonical)
        if (
            parsed_canonical.scheme != "https"
            or parsed_canonical.netloc.lower() != expected_host
            or not parsed_canonical.path.startswith("/")
        ):
            errors.append(f"{rel}: canonical is not an absolute site URL: {canonical!r}")
        if canonical in seen_canonicals:
            errors.append(f"{rel}: canonical duplicates {seen_canonicals[canonical]}")
        seen_canonicals[canonical] = rel
        if not _local_url_exists(site, site_url, canonical):
            errors.append(f"{rel}: canonical target does not exist in site: {canonical}")

        page_lang = parser.html_langs[0] if parser.html_langs else ""
        is_en = page_lang == "en" or parsed_canonical.path.startswith("/en/")
        if page_lang == "en" and not parsed_canonical.path.startswith("/en/"):
            errors.append(f"{rel}: en page canonical must live under /en/: {canonical}")
        if page_lang.startswith("zh-Hant") and parsed_canonical.path.startswith("/en/"):
            errors.append(f"{rel}: zh-Hant page canonical must not live under /en/: {canonical}")

        if len(parser.descriptions) != 1 or not parser.descriptions[0]:
            errors.append(f"{rel}: expected exactly one non-empty meta description")
        for key in ("og:title", "og:description", "og:image", "og:url", "og:locale", "og:type"):
            values = parser.og.get(key, [])
            if len(values) != 1 or not values[0]:
                errors.append(f"{rel}: expected exactly one non-empty {key} meta")
        if parser.og.get("og:url") != [canonical]:
            errors.append(f"{rel}: og:url must match canonical {canonical}")
        expected_locale = "en_US" if is_en else "zh_TW"
        og_locales = parser.og.get("og:locale", [])
        if len(og_locales) == 1 and og_locales[0] != expected_locale:
            errors.append(f"{rel}: og:locale must be {expected_locale} for this language")
        for key in ("twitter:card", "twitter:title", "twitter:description", "twitter:image"):
            values = parser.twitter.get(key, [])
            if len(values) != 1 or not values[0]:
                errors.append(f"{rel}: expected exactly one non-empty {key} meta")
        for twitter_key, og_key in (
            ("twitter:title", "og:title"),
            ("twitter:description", "og:description"),
            ("twitter:image", "og:image"),
        ):
            twitter_values = parser.twitter.get(twitter_key, [])
            og_values = parser.og.get(og_key, [])
            if len(twitter_values) == 1 and len(og_values) == 1 and twitter_values[0] != og_values[0]:
                errors.append(f"{rel}: {twitter_key} must match {og_key}")

        if not parser.alternates:
            errors.append(f"{rel}: missing hreflang alternate links")
        hreflang_keys = [key for key, _ in parser.alternates]
        if len(hreflang_keys) != len(set(hreflang_keys)):
            errors.append(f"{rel}: duplicate hreflang alternate entries")
        alternates = dict(parser.alternates)
        for key, href in parser.alternates:
            if key not in {"zh-Hant", "en", "x-default"}:
                errors.append(f"{rel}: unsupported hreflang value {key!r}")
            parsed_href = urlparse(href)
            if (
                parsed_href.scheme != "https"
                or parsed_href.netloc.lower() != expected_host
                or not href.startswith(site_url)
            ):
                errors.append(f"{rel}: hreflang={key} is not an absolute site URL: {href!r}")
            elif not _local_url_exists(site, site_url, href):
                errors.append(f"{rel}: hreflang={key} target does not exist in site: {href}")
        if "x-default" not in alternates:
            errors.append(f"{rel}: missing hreflang=x-default")
        if ("zh-Hant" in alternates) != ("en" in alternates):
            errors.append(f"{rel}: hreflang zh-Hant and en must be declared together")

        if not parser.json_ld:
            errors.append(f"{rel}: missing JSON-LD structured data")
        for block in parser.json_ld:
            errors.extend(_json_ld_errors(block, rel, is_en))

    pairs = [
        ("index.html", "en/index.html", "/", "/en/"),
        ("contact/index.html", "en/contact/index.html", "/contact/", "/en/contact/"),
    ]
    for project in info.get("projects", []):
        slug = project.get("slug")
        if isinstance(slug, str) and slug:
            pairs.append((
                f"projects/{slug}/index.html",
                f"en/projects/{slug}/index.html",
                case_url(project, "zh"),
                case_url(project, "en"),
            ))
    for zh_rel, en_rel, zh_route, en_route in pairs:
        errors.extend(
            _seo_pair_errors(site, site_url, zh_rel, en_rel, zh_route, en_route, parsed_pages)
        )
    return errors


def reference_errors(site: Path = SITE, version: str | None = None) -> list[str]:
    errors: list[str] = []
    expected_version = VERSION if version is None else version
    for html in sorted(site.rglob("*.html")):
        text = html.read_text(encoding="utf-8")
        rel = html.relative_to(site)
        parser = RefParser()
        parser.feed(text)
        for _, ref in parser.refs:
            if is_local_static_asset(ref):
                versions = parse_qs(urlparse(ref).query).get("v", [])
                if versions != [expected_version]:
                    errors.append(
                        f"local CSS/JS reference is not cache-busted with v={expected_version} "
                        f"in {rel}: {ref}"
                    )
            try:
                target = resolve_local(html, ref, site)
            except ValueError:
                errors.append(f"local reference escapes site root in {rel}: {ref}")
                continue
            if target is not None and not target.exists():
                errors.append(f"broken local reference in {rel}: {ref}")
    return errors


def performance_errors(site: Path = SITE, projects: list[dict] | None = None) -> list[str]:
    errors: list[str] = []
    dimensions: dict[str, tuple[int, int]] = {}
    for project in PROJECTS if projects is None else projects:
        slug = project["slug"]
        png = site / "assets" / "projects" / f"{slug}.png"
        webp = site / "assets" / "projects" / f"{slug}.webp"
        size = png_dimensions(png)
        if not size:
            errors.append(f"missing readable PNG dimensions for {slug}")
        else:
            dimensions[slug] = size
        webp_size = webp_dimensions(webp)
        if not webp_size:
            errors.append(f"missing readable WebP dimensions for {slug}")
        elif size and webp_size != size:
            errors.append(f"PNG/WebP dimensions differ for {slug}: {size[0]}x{size[1]} vs {webp_size[0]}x{webp_size[1]}")

    for html in sorted(site.rglob("*.html")):
        text = html.read_text(encoding="utf-8")
        for match in re.finditer(r'<img\b[^>]*src="[^"]*assets/projects/([^/".]+)\.(?:webp|png|svg)"[^>]*>', text, re.I):
            slug, tag = match.group(1), match.group(0)
            size = dimensions.get(slug)
            if not size:
                continue
            width, height = size
            if f'width="{width}"' not in tag or f'height="{height}"' not in tag:
                errors.append(f"intrinsic dimensions mismatch for {slug} in {html.relative_to(site)}; expected {width}x{height}")
            if 'decoding="async"' not in tag:
                errors.append(f"async decoding missing for {slug} in {html.relative_to(site)}")

    profile_path = site / "assets" / "profile.webp"
    size = webp_dimensions(profile_path)
    if not size:
        errors.append("local profile image is missing or invalid WebP: assets/profile.webp")
    elif size != (428, 592):
        errors.append(f"profile image must match the full 428x592 portrait: {size[0]}x{size[1]}")

    for rel, src in (("index.html", "assets/profile.webp"), ("en/index.html", "../assets/profile.webp")):
        path = site / rel
        if not path.is_file():
            continue
        match = re.search(rf'<img\b[^>]*src="{re.escape(src)}"[^>]*>', path.read_text(encoding="utf-8"), re.I)
        if not match:
            errors.append(f"local profile image missing from {rel}")
            continue
        tag = match.group(0)
        if 'width="428"' not in tag or 'height="592"' not in tag:
            errors.append(f"profile image intrinsic dimensions missing from {rel}")
        if 'decoding="async"' not in tag:
            errors.append(f"profile image async decoding missing from {rel}")

    css = site / "assets" / "styles.css"
    if not css.is_file():
        errors.append("deployed styles.css missing")
    else:
        text = css.read_text(encoding="utf-8")
        if ":focus-visible" not in text:
            errors.append("global focus-visible styling missing from deployed CSS")
        if "prefers-reduced-motion: reduce" not in text:
            errors.append("reduced-motion rules missing from deployed CSS")
        for variant in ("achievements", "projects", "skills"):
            if f".section-band--{variant}" not in text:
                errors.append(f"missing {variant} section color band in CSS")
    return errors


def observability_errors() -> list[str]:
    errors: list[str] = []
    version_path, manifest_path = SITE / "version.json", SITE / "build-manifest.json"
    if not version_path.is_file():
        return ["version.json missing"]
    if not manifest_path.is_file():
        return ["build-manifest.json missing"]
    version = json.loads(version_path.read_text(encoding="utf-8"))
    manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    if version.get("version") != VERSION:
        errors.append("version.json version does not match VERSION")
    commit = version.get("commit")
    if commit != "local" and (not isinstance(commit, str) or not re.fullmatch(r"[0-9a-f]{40}", commit)):
        errors.append("version.json commit is not a full SHA or 'local'")
    if (manifest.get("version"), manifest.get("commit")) != (version.get("version"), version.get("commit")):
        errors.append("build manifest identity does not match version.json")
    if os.environ.get("GITHUB_ACTIONS") == "true":
        run_id, run_number = env_int("GITHUB_RUN_ID"), env_int("GITHUB_RUN_NUMBER")
        repository = os.environ.get("GITHUB_REPOSITORY", "")
        if version.get("run_id") != run_id:
            errors.append("version.json run_id does not match GitHub Actions")
        if version.get("run_number") != run_number:
            errors.append("version.json run_number does not match GitHub Actions")
        if version.get("ref") != os.environ.get("GITHUB_REF"):
            errors.append("version.json ref does not match GitHub Actions")
        if version.get("workflow_run") != f"https://github.com/{repository}/actions/runs/{run_id}":
            errors.append("version.json workflow_run URL is incorrect")
        if not version.get("workflow"):
            errors.append("version.json workflow name is missing in CI")
    else:
        for key in ("run_id", "run_number", "workflow_run"):
            if version.get(key) is not None:
                errors.append(f"local version.json unexpectedly contains {key}")
    return errors


def resolve_local(source: Path, value: str, site: Path = SITE) -> Path | None:
    parsed = urlparse(value)
    if parsed.scheme in {"http", "https", "mailto", "tel", "data", "javascript"} or value.startswith("//"):
        return None
    path = parsed.path
    if not path or path.startswith("#"):
        return None
    site_root = site.resolve()
    if path.startswith("/"):
        candidate = site_root / path.lstrip("/")
    else:
        candidate = source.resolve().parent / path
    if path.endswith("/"):
        candidate = candidate / "index.html"
    elif candidate.is_dir():
        candidate = candidate / "index.html"
    resolved = candidate.resolve()
    if not resolved.is_relative_to(site_root):
        raise ValueError(f"local reference escapes site root: {value}")
    return resolved


def is_local_static_asset(value: str) -> bool:
    parsed = urlparse(value)
    if parsed.scheme or value.startswith("//"):
        return False
    return parsed.path.lower().endswith((".css", ".js"))


VOID_ELEMENTS = {
    "area", "base", "br", "col", "embed", "hr", "img", "input",
    "link", "meta", "param", "source", "track", "wbr",
}
HEADING_LEVELS = {"h1": 1, "h2": 2, "h3": 3, "h4": 4, "h5": 5, "h6": 6}


class A11yParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.html_langs: list[str] = []
        self.headings: list[tuple[int, int]] = []
        self.images: list[dict] = []
        self.controls: list[dict] = []
        self.ids: list[str] = []
        self.anchors: list[dict] = []
        self.skip_links: list[dict] = []
        self.blank_links: list[dict] = []
        self.main_present = False
        self._stack: list[tuple[str, bool, bool, dict | None]] = []
        self._hidden_depth = 0
        self._suppress_depth = 0

    def _start(self, tag: str, attrs: list[tuple[str, str | None]], self_closing: bool) -> None:
        tag = tag.lower()
        keys = {key.lower() for key, _ in attrs}
        data = {key.lower(): (value or "") for key, value in attrs}
        line = self.getpos()[0]
        hides = "hidden" in keys or data.get("aria-hidden", "").strip().lower() == "true"
        suppresses = tag in {"script", "style", "template"}
        hidden_here = self._hidden_depth > 0 or hides
        suppressed_here = self._suppress_depth > 0 or suppresses

        if tag == "html":
            self.html_langs.append(data.get("lang", "").strip())
        if data.get("id", "").strip():
            self.ids.append(data["id"].strip())
        if tag == "main":
            self.main_present = True
        if tag in HEADING_LEVELS:
            self.headings.append((HEADING_LEVELS[tag], line))

        control: dict | None = None
        if tag == "img":
            self.images.append({
                "src": data.get("src", "").strip(),
                "has_alt": "alt" in keys,
                "alt": data.get("alt", ""),
                "width": data.get("width", "").strip(),
                "height": data.get("height", "").strip(),
                "line": line,
                "hidden": hidden_here,
            })
            if not hidden_here and not suppressed_here and data.get("alt", "").strip():
                for _, _, _, active in self._stack:
                    if active is not None and not active["hidden"]:
                        active["parts"].append(data["alt"].strip())
        elif tag in {"a", "button"}:
            control = {
                "tag": tag,
                "attrs": data,
                "line": line,
                "hidden": hidden_here,
                "parts": [],
            }
            self.controls.append(control)
            if tag == "a":
                if "href" in keys:
                    href = data.get("href", "").strip()
                    entry = {
                        "href": href,
                        "line": line,
                        "classes": set(data.get("class", "").split()),
                    }
                    self.anchors.append(entry)
                    if "skip-link" in entry["classes"]:
                        self.skip_links.append(entry)
                    if data.get("target", "").strip().lower() == "_blank":
                        self.blank_links.append({
                            "href": href,
                            "rel": set(data.get("rel", "").lower().split()),
                            "line": line,
                        })

        if self_closing or tag in VOID_ELEMENTS:
            if tag in VOID_ELEMENTS and control is not None:
                pass
            return
        self._stack.append((tag, hides, suppresses, control))
        if hides:
            self._hidden_depth += 1
        if suppresses:
            self._suppress_depth += 1

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._start(tag, attrs, False)

    def handle_startendtag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self._start(tag, attrs, True)

    def handle_endtag(self, tag: str) -> None:
        tag = tag.lower()
        if tag in VOID_ELEMENTS:
            return
        for index in range(len(self._stack) - 1, -1, -1):
            open_tag, hides, suppresses, _ = self._stack[index]
            if open_tag != tag:
                continue
            for popped_tag, popped_hides, popped_suppresses, _ in self._stack[index:]:
                if popped_hides:
                    self._hidden_depth -= 1
                if popped_suppresses:
                    self._suppress_depth -= 1
            del self._stack[index:]
            return

    def handle_data(self, data: str) -> None:
        if self._hidden_depth > 0 or self._suppress_depth > 0:
            return
        if not data.strip():
            return
        for _, _, _, control in self._stack:
            if control is not None and not control["hidden"]:
                control["parts"].append(data.strip())


def _parse_site_pages(site: Path) -> dict[str, A11yParser]:
    pages: dict[str, A11yParser] = {}
    for path in sorted(site.rglob("*.html")):
        parser = A11yParser()
        parser.feed(path.read_text(encoding="utf-8"))
        parser.close()
        pages[path.relative_to(site).as_posix()] = parser
    return pages


def _control_name(control: dict) -> str:
    label = control["attrs"].get("aria-label", "").strip()
    if label:
        return label
    return " ".join(" ".join(control["parts"]).split())


def _positive_int(value: str) -> bool:
    return value.isdigit() and int(value) > 0


def a11y_errors(site: Path = SITE) -> list[str]:
    errors: list[str] = []
    pages = _parse_site_pages(site)
    for rel, parser in pages.items():
        if len(parser.html_langs) != 1 or not parser.html_langs[0]:
            errors.append(f"{rel}: <html lang> must be declared exactly once and non-empty")
        else:
            lang = parser.html_langs[0]
            if rel.startswith("en/"):
                if lang != "en":
                    errors.append(f"{rel}: English page must declare <html lang=\"en\">, got {lang!r}")
            elif not lang.startswith("zh-Hant"):
                errors.append(f"{rel}: Chinese page must declare a zh-Hant <html lang>, got {lang!r}")

        if not parser.headings:
            errors.append(f"{rel}: missing heading structure")
        else:
            levels = [level for level, _ in parser.headings]
            if levels.count(1) != 1:
                errors.append(f"{rel}: expected exactly one <h1>, found {levels.count(1)}")
            if levels[0] != 1:
                errors.append(f"{rel}: first heading must be <h1>, found <h{levels[0]}>")
            previous = 0
            for level, line in parser.headings:
                if previous and level > previous + 1:
                    errors.append(
                        f"{rel}:{line}: heading level jumps from <h{previous}> to <h{level}>"
                    )
                previous = level

        for image in parser.images:
            src = image["src"] or "(missing src)"
            line = image["line"]
            if not image["has_alt"]:
                errors.append(f"{rel}:{line}: <img> missing alt attribute: {src}")
            elif image["alt"] and not image["alt"].strip():
                errors.append(f"{rel}:{line}: <img> alt attribute is whitespace-only: {src}")
            if not _positive_int(image["width"]) or not _positive_int(image["height"]):
                errors.append(f"{rel}:{line}: <img> needs positive integer width and height: {src}")

        for control in parser.controls:
            if control["hidden"]:
                continue
            if not _control_name(control):
                errors.append(
                    f"{rel}:{control['line']}: <{control['tag']}> has no accessible name"
                )

        duplicates = [value for value, count in Counter(parser.ids).items() if count > 1]
        for value in sorted(duplicates):
            errors.append(f"{rel}: duplicate id {value!r}")

        if parser.main_present and not parser.skip_links:
            errors.append(f"{rel}: <main> is missing a .skip-link")
        for skip in parser.skip_links:
            href = skip["href"]
            if not href.startswith("#") or len(href) < 2:
                errors.append(f"{rel}:{skip['line']}: skip-link must target an in-page id, got {href!r}")
            elif href[1:] not in parser.ids:
                errors.append(f"{rel}:{skip['line']}: skip-link target not found: {href}")

        for link in parser.blank_links:
            href = link["href"]
            if href.startswith(("http://", "https://", "//")):
                missing = {"noopener", "noreferrer"} - link["rel"]
                if missing:
                    errors.append(
                        f"{rel}:{link['line']}: external target=_blank link missing "
                        f"rel={' '.join(sorted(missing))}: {href}"
                    )

    for rel, parser in pages.items():
        if rel.startswith("demos/") or rel == "404.html":
            continue
        if rel.startswith("en/"):
            zh_rel = rel[3:]
            en_rel = rel
        else:
            en_rel = "en/" + rel
            zh_rel = rel
        if zh_rel not in pages or en_rel not in pages or zh_rel == en_rel:
            continue
        source = site / rel
        target = pages[en_rel] if rel == zh_rel else pages[zh_rel]
        target_name = en_rel if rel == zh_rel else zh_rel
        target_path = (site / target_name).resolve()
        found = False
        for anchor in parser.anchors:
            try:
                resolved = resolve_local(source, anchor["href"], site)
            except ValueError:
                resolved = None
            if resolved == target_path:
                found = True
                break
        if not found:
            errors.append(f"{rel}: missing language switch link to {target_name}")
        if not target.html_langs:
            errors.append(f"{target_name}: missing <html lang>")
    return errors


REQUIRED_PROJECT_FIELDS = (
    "slug", "order", "badge", "title", "card_description", "tags",
    "image_alt", "media", "case_facts", "case_page",
)
REQUIRED_CASE_PAGE_FIELDS = ("title", "description", "og_title", "og_description")


def _localized_nonempty(value: object) -> bool:
    if isinstance(value, dict):
        return all(
            isinstance(value.get(locale), str) and bool(value[locale].strip())
            for locale in ("zh", "en")
        )
    return isinstance(value, str) and bool(value.strip())


def _empty_string_errors(node: object, path: str, errors: list[str]) -> None:
    if isinstance(node, str):
        if not node.strip():
            errors.append(f"data/projects.json[{path}] is empty or whitespace-only")
    elif isinstance(node, dict):
        for key, value in node.items():
            _empty_string_errors(value, f"{path}.{key}", errors)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            _empty_string_errors(value, f"{path}[{index}]", errors)


def data_integrity_errors(
    data: dict | None = None,
    site: Path | None = None,
    cases_dir: Path | None = None,
) -> list[str]:
    errors: list[str] = []
    info = DATA if data is None else data
    cases = (ROOT / "data" / "case-studies") if cases_dir is None else Path(cases_dir)
    if not isinstance(info, dict):
        return ["data/projects.json must contain a JSON object"]
    for key in ("site_url", "project_year"):
        if not isinstance(info.get(key), str) or not info[key].strip():
            errors.append(f"data/projects.json missing non-empty {key}")
    for key in ("selected_title", "selected_heading"):
        if not _localized_nonempty(info.get(key)):
            errors.append(f"data/projects.json {key} must have non-empty zh and en strings")
    _empty_string_errors(info, "$", errors)

    projects = info.get("projects")
    if not isinstance(projects, list) or not projects:
        errors.append("data/projects.json must define a non-empty projects list")
        return errors
    slugs: list[str] = []
    for index, project in enumerate(projects):
        prefix = f"projects[{index}]"
        if not isinstance(project, dict):
            errors.append(f"{prefix} must be an object")
            continue
        slug = project.get("slug")
        if not isinstance(slug, str) or not slug.strip():
            errors.append(f"{prefix} missing non-empty slug")
            slug = f"#{index}"
        else:
            slug = slug.strip()
            if slug in slugs:
                errors.append(f"duplicate project slug {slug!r}")
            slugs.append(slug)
        for field in REQUIRED_PROJECT_FIELDS:
            if field not in project:
                errors.append(f"project {slug}: missing required field {field!r}")
        if not isinstance(project.get("order"), int) or isinstance(project.get("order"), bool):
            errors.append(f"project {slug}: order must be an integer")
        for field in ("title", "card_description", "image_alt"):
            if not _localized_nonempty(project.get(field)):
                errors.append(f"project {slug}: {field} must have non-empty zh and en strings")
        tags = project.get("tags")
        if not isinstance(tags, dict):
            errors.append(f"project {slug}: tags must be bilingual")
        else:
            zh_tags = tags.get("zh")
            en_tags = tags.get("en")
            if not isinstance(zh_tags, list) or not isinstance(en_tags, list):
                errors.append(f"project {slug}: tags.zh and tags.en must be lists")
            else:
                if not zh_tags or not en_tags:
                    errors.append(f"project {slug}: tags.zh and tags.en must be non-empty")
                if len(zh_tags) != len(en_tags):
                    errors.append(f"project {slug}: tags.zh and tags.en lengths differ")
                if any(not isinstance(t, str) or not t.strip() for t in zh_tags + en_tags):
                    errors.append(f"project {slug}: tags must contain non-empty strings")
        media = project.get("media")
        if not isinstance(media, dict):
            errors.append(f"project {slug}: media must be an object")
        else:
            media_type = media.get("type")
            if not isinstance(media_type, str) or not media_type.strip():
                errors.append(f"project {slug}: media.type missing")
            elif media_type not in {"tracked_snapshot", "svg_render", "local_capture", "public_site_capture"}:
                errors.append(f"project {slug}: unsupported media.type {media_type!r}")
            source = media.get("source")
            url = media.get("url")
            if source is not None:
                if not isinstance(source, str) or not source.strip():
                    errors.append(f"project {slug}: media.source is empty")
                elif not (ROOT / source).exists():
                    errors.append(f"project {slug}: media.source does not exist: {source}")
            elif not (isinstance(url, str) and url.startswith(("https://", "http://"))):
                errors.append(f"project {slug}: media requires a source file or http(s) url")
            for key in ("fallback_source",):
                fallback = media.get(key)
                if fallback is not None:
                    if not isinstance(fallback, str) or not fallback.strip():
                        errors.append(f"project {slug}: media.{key} is empty")
                    elif not (ROOT / fallback).exists():
                        errors.append(f"project {slug}: media.{key} does not exist: {fallback}")
            if media_type in {"svg_render", "local_capture", "public_site_capture"}:
                for key in ("width", "height"):
                    if not isinstance(media.get(key), int) or isinstance(media.get(key), bool) or media[key] <= 0:
                        errors.append(f"project {slug}: media.{key} must be a positive integer")
        case_facts = project.get("case_facts")
        if not isinstance(case_facts, dict):
            errors.append(f"project {slug}: case_facts must be an object")
        else:
            for key in ("role", "scope", "status", "stack"):
                if key not in case_facts:
                    errors.append(f"project {slug}: case_facts missing {key!r}")
                elif not _localized_nonempty(case_facts[key]):
                    errors.append(f"project {slug}: case_facts.{key} must be non-empty")
        case_page = project.get("case_page")
        if not isinstance(case_page, dict):
            errors.append(f"project {slug}: case_page must be bilingual")
        else:
            for locale in ("zh", "en"):
                entry = case_page.get(locale)
                if not isinstance(entry, dict):
                    errors.append(f"project {slug}: case_page.{locale} must be an object")
                    continue
                for key in REQUIRED_CASE_PAGE_FIELDS:
                    if not isinstance(entry.get(key), str) or not entry[key].strip():
                        errors.append(f"project {slug}: case_page.{locale}.{key} missing or empty")
        for optional in ("evidence", "demo_hint", "live_label"):
            if project.get(optional) is not None and not _localized_nonempty(project[optional]):
                errors.append(f"project {slug}: {optional} must be non-empty bilingual content")
        visual = project.get("case_visual")
        if visual is not None:
            if not isinstance(visual, dict) or not _localized_nonempty(visual.get("caption")):
                errors.append(f"project {slug}: case_visual.caption must have non-empty zh and en strings")
        if project.get("demo_hint") and not project.get("live"):
            errors.append(f"project {slug}: demo_hint requires a live URL")
        for field in ("live", "repo"):
            value = project.get(field)
            if value is not None and (not isinstance(value, str) or not value.startswith(("https://", "http://"))):
                errors.append(f"project {slug}: {field} must be an http(s) URL or null")

        for locale in ("zh", "en"):
            fragment = cases / f"{slug}.{locale}.html"
            if not fragment.is_file():
                errors.append(f"project {slug}: missing case study fragment {fragment.name}")
                continue
            text = fragment.read_text(encoding="utf-8")
            if not text.strip():
                errors.append(f"project {slug}: case study fragment {fragment.name} is empty")
            elif not re.search(r"<h1\b", text, re.I):
                errors.append(f"project {slug}: case study fragment {fragment.name} is missing <h1>")

    if cases.is_dir():
        for fragment in sorted(cases.glob("*.html")):
            match = re.fullmatch(r"(.+)\.(zh|en)\.html", fragment.name)
            if not match:
                errors.append(f"unrecognized case study fragment: {fragment.name}")
                continue
            slug = match.group(1)
            if slug not in slugs:
                errors.append(f"orphan case study fragment for unknown project: {fragment.name}")

    if site is not None:
        for slug in slugs:
            for locale in ("zh", "en"):
                prefix = "en/" if locale == "en" else ""
                output = site / f"{prefix}projects" / slug / "index.html"
                if not output.is_file():
                    errors.append(f"missing rendered case study page: {prefix}projects/{slug}/index.html")
        for prefix in ("projects", "en/projects"):
            directory = site / prefix
            if not directory.is_dir():
                continue
            for child in sorted(directory.iterdir()):
                if child.is_dir() and child.name not in slugs:
                    errors.append(f"orphan rendered case study directory: {prefix}/{child.name}")
    return errors


def link_health_errors(site: Path = SITE) -> list[str]:
    errors: list[str] = []
    pages = _parse_site_pages(site)
    id_cache: dict[Path, list[str]] = {}

    def target_ids(path: Path) -> list[str]:
        resolved = path.resolve()
        if resolved not in id_cache:
            if resolved.suffix.lower() == ".html":
                parser = A11yParser()
                parser.feed(resolved.read_text(encoding="utf-8"))
                parser.close()
                id_cache[resolved] = parser.ids
            else:
                id_cache[resolved] = []
        return id_cache[resolved]

    for rel, parser in pages.items():
        source = site / rel
        own_ids = set(parser.ids)
        for anchor in parser.anchors:
            href = anchor["href"]
            line = anchor["line"]
            if not href:
                errors.append(f"{rel}:{line}: anchor has an empty href")
                continue
            parsed = urlparse(href)
            if parsed.scheme in {"http", "https", "mailto", "tel", "data", "javascript"} or href.startswith("//"):
                continue
            if not parsed.path:
                if not parsed.fragment:
                    errors.append(f"{rel}:{line}: placeholder anchor href={href!r} has no target")
                elif parsed.fragment not in own_ids:
                    errors.append(f"{rel}:{line}: dead in-page anchor #{parsed.fragment}")
                continue
            try:
                target = resolve_local(source, href, site)
            except ValueError:
                continue
            if target is None:
                continue
            if not target.exists():
                continue
            if parsed.fragment and target.suffix.lower() == ".html":
                if parsed.fragment not in set(target_ids(target)):
                    try:
                        target_rel = target.relative_to(site.resolve()).as_posix()
                    except ValueError:
                        target_rel = str(target)
                    errors.append(f"{rel}:{line}: dead anchor {href} (target {target_rel} has no #{parsed.fragment})")
    return errors


def main() -> int:
    errors: list[str] = []
    if not SITE.exists():
        print("_site does not exist; run scripts/build_site.sh first", file=sys.stderr)
        return 2

    if not SEMVER_RE.fullmatch(VERSION):
        errors.append(f"VERSION is not valid SemVer: {VERSION!r}")
    if not RELEASE_VERSIONS or RELEASE_VERSIONS[0] != VERSION:
        errors.append("CHANGELOG.md newest release does not match VERSION")

    for rel in REQUIRED:
        if not (SITE / rel).exists():
            errors.append(f"missing required output: {rel}")

    version_path = SITE / "version.json"
    if version_path.exists():
        try:
            published_version = json.loads(version_path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as exc:
            errors.append(f"version.json is invalid JSON: {exc}")
        else:
            if published_version.get("version") != VERSION:
                errors.append("version.json does not match VERSION")
            commit = published_version.get("commit", "")
            if commit != "local" and not re.fullmatch(r"[0-9a-f]{40}", commit):
                errors.append("version.json commit is neither a full Git SHA nor 'local'")
            build_time = published_version.get("build_time", "")
            try:
                parsed_build_time = datetime.fromisoformat(build_time)
            except (TypeError, ValueError):
                errors.append("version.json build_time is not valid ISO 8601")
            else:
                if parsed_build_time.tzinfo is None:
                    errors.append("version.json build_time is missing timezone information")
            if published_version.get("environment") != expected_environment():
                errors.append(
                    f"version.json environment is {published_version.get('environment')!r}; "
                    f"expected {expected_environment()!r}"
                )
            if published_version.get("changelog") != "https://yoya9933.page/changelog/":
                errors.append("version.json changelog does not point to the public changelog page")

    for retired in (SITE / "projects/ncku-return-os", SITE / "en/projects/ncku-return-os"):
        if retired.exists():
            errors.append(f"retired credit-map page leaked into deployment: {retired.relative_to(SITE)}")
    if (SITE / "dist").exists():
        errors.append("stale dist directory leaked into deployment artifact")
    if (SITE / "assets/Yu_CV_source.html").exists():
        errors.append("CV source HTML leaked into deployment artifact")

    html_files = sorted(SITE.rglob("*.html"))
    version_meta = f'name="application-version" content="{VERSION}"'
    for html in html_files:
        text = html.read_text(encoding="utf-8")
        rel = html.relative_to(SITE)
        for token in FORBIDDEN:
            if token in text:
                errors.append(f"forbidden token {token!r} found in {rel}")
        if version_meta not in text:
            errors.append(f"website version metadata missing from {rel}")
        if "<main" in text and ('class="skip-link"' not in text or not re.search(r'<main\b[^>]*id="main"', text, re.I)):
            errors.append(f"{rel}: missing skip-link/main target")
        if not (rel.parts and rel.parts[0] == "demos"):
            if 'data-theme="light"' not in text:
                errors.append(f"{rel}: published portfolio page is not fixed to light theme")
            if 'name="theme-color"' not in text or '#f6f8ff' not in text:
                errors.append(f"{rel}: missing light theme-color meta")
        if "menu-toggle" in text and "aria-label=" not in text:
            errors.append(f"{rel}: menu toggle lacks initial accessible label")
        for tag in re.findall(r'<a\b[^>]*target="_blank"[^>]*>', text, re.I):
            if "noopener" not in tag or "noreferrer" not in tag:
                errors.append(f"{rel}: unsafe target=_blank link")

    changelog_path = SITE / "changelog/index.html"
    if changelog_path.exists():
        changelog = changelog_path.read_text(encoding="utf-8")
        if f">v{VERSION}</h2>" not in changelog:
            errors.append("public changelog does not contain the current VERSION")
        if f"/releases/tag/v{VERSION}" not in changelog:
            errors.append("public changelog does not link the current GitHub Release")
        if len(RELEASE_VERSIONS) > 1:
            previous = RELEASE_VERSIONS[1]
            compare_path = f"/compare/v{previous}...v{VERSION}"
            if compare_path not in changelog:
                errors.append(f"public changelog does not compare v{previous} to v{VERSION}")

    cv_source = (ROOT / "assets/Yu_CV_source.html").read_text(encoding="utf-8")
    for token in ("Research Assistant / PM · R.O.C. Naval Academy", "海軍軍官學校｜研究助理兼 PM"):
        if token not in cv_source:
            errors.append(f"Naval Academy RA/PM role missing from bilingual CV: {token}")
    for token in ("水庫自動化報表", "automated reservoir reports", "影片剪輯及配音", "voice-overs"):
        if token not in cv_source:
            errors.append(f"NCKU research assistant duties missing from bilingual CV: {token}")
    for token in ("National Taiwan University", "國立臺灣大學", "marine maps", "海洋地圖"):
        if token not in cv_source:
            errors.append(f"NTU research assistant details missing from bilingual CV: {token}")

    cv_sections = re.findall(r'<div class="research-list">(.*?)</div>', cv_source, flags=re.S)
    if len(cv_sections) != 2:
        errors.append("expected bilingual CV experience sections")
    else:
        expected_names = (
            ("NCKU Department of Hydraulic and Ocean Engineering", "NCKU Center for Teaching and Learning Development", "National Taiwan University", "R.O.C. Naval Academy"),
            ("國立成功大學水利及海洋工程學系", "國立成功大學教學發展中心", "國立臺灣大學", "海軍軍官學校"),
        )
        expected_dates = (("2026.08", "Present"), ("2026.06", "Present"), ("2026.01", "Present"), ("2024.03", "2026.02"))
        for section, names in zip(cv_sections, expected_names):
            cards = re.findall(r'<article class="research-item">(.*?)</article>', section, flags=re.S)
            if len(cards) != 4:
                errors.append("CV experience list must contain four entries")
                continue
            for card, name, (start, end) in zip(cards, names, expected_dates):
                local_end = "現任" if end == "Present" and "國立" in name else end
                if name not in card or start not in card or local_end not in card:
                    errors.append(f"CV experience chronological order/date incorrect: {name}")

    faq = next((project for project in PROJECTS if project["slug"] == "academic-faq-chatbot"), None)
    autovote = next((project for project in PROJECTS if project["slug"] == "autovote"), None)
    credit_map = next((project for project in PROJECTS if project["slug"] == "ncku-credit-map"), None)
    flagship = [project["slug"] for project in selected_projects(DATA)[:3]]
    if len(PROJECTS) != 13 or faq is None or faq["order"] != 2 or autovote is None or autovote["order"] != 7:
        errors.append("Portfolio must include thirteen projects, with FAQ second and AutoVote seventh")
    if flagship != ["buoy", "academic-faq-chatbot", "shareholder-cms"]:
        errors.append(f"flagship order must be buoy, FAQ, CMS; got {flagship}")
    if credit_map is None or credit_map.get("live") != "https://yoya9933.page/ncku-credit-map/":
        errors.append("credit-map must be in Selected Work with its live demo link")
    if autovote is not None and (autovote.get("repo") is not None or autovote.get("live") is not None):
        errors.append("AutoVote must not link its private repository or the offline portal")
    for locale, required in (
        ("zh", ("Google", "DPAPI", "既有投票紀錄", "一次本機授權測試整理了 22 張", "新票提交維持關閉", "只完成模擬測試", "公開 Demo 暫停", "為什麼做這個工具？", "它能幫上什麼忙？")),
        ("en", ("Google", "DPAPI", "existing voting records", "One authorized local test processed 22 receipts", "New ballot submission stays disabled", "only been tested in simulation", "public demo is offline", "Why I built it", "How it helps")),
    ):
        source = ROOT / "data" / "case-studies" / f"autovote.{locale}.html"
        content = source.read_text(encoding="utf-8") if source.is_file() else ""
        for token in required:
            if token not in content:
                errors.append(f"AutoVote case study missing {token} ({locale})")
        if 'class="case-hero shell autovote-hero"' not in content or 'class="case-content shell autovote-story"' not in content:
            errors.append(f"AutoVote story layout hooks missing ({locale})")
        if content.count('<article class="case-card">') != 6 or content.count('<article class="case-card"><strong>') != content.count('</strong><p>'):
            errors.append(f"AutoVote content cards must have separate headings and paragraphs ({locale})")
    autovote_css = (ROOT / "assets/styles.css").read_text(encoding="utf-8")
    if ".autovote-story .case-section { display: block;" not in autovote_css:
        errors.append("AutoVote story sections must not use the narrow side-label grid")
    for token in ('body.autovote-page {', '"Noto Sans CJK TC"', '"Microsoft JhengHei"', '.autovote-hero .case-facts dt {', '.autovote-story .case-card p {'):
        if token not in autovote_css:
            errors.append(f"AutoVote CJK typography missing: {token}")
    if "font-family: var(--sans);" not in autovote_css.split("body.autovote-page {", 1)[-1].split("}", 1)[0]:
        errors.append("AutoVote font family must be set on the whole page")
    for locale in ("zh", "en"):
        source = ROOT / "data" / "case-studies" / f"academic-faq-chatbot.{locale}.html"
        content = source.read_text(encoding="utf-8") if source.is_file() else ""
        for token in ("137", "BM25", "BGE-M3", "Ollama"):
            if token not in content:
                errors.append(f"Academic FAQ case study missing {token} ({locale})")

    selected = selected_projects(DATA)
    selected_index = {project["slug"]: index for index, project in enumerate(selected)}
    timeline_groups = json.loads((ROOT / "data/timeline.json").read_text(encoding="utf-8"))["groups"]
    timeline_count = sum(len(group["items"]) for group in timeline_groups)
    featured_items = [
        item for group in timeline_groups for item in group["items"] if item.get("featured")
    ]
    featured = len(featured_items)
    if featured != 3:
        errors.append(f"featured achievement selection must contain 3 entries, got {featured}")
    for rel, locale in (("index.html", "zh"), ("en/index.html", "en")):
        home_path = SITE / rel
        if not home_path.exists():
            continue
        home = home_path.read_text(encoding="utf-8")
        for token in ("hero", "profile-card", "projects-grid", "project-card", "skill-groups", "timeline", "contact"):
            if token not in home:
                errors.append(f"portfolio block {token!r} missing from {rel}")
        if home.count('class="experience-item"') != 4 or 'href="#experience"' not in home:
            errors.append(f"research experience section incomplete in {rel}")
        experience_cards = re.findall(r'<article class="experience-item">(.*?)</article>', home, flags=re.S)
        expected_experience = (
            ("國立成功大學水利及海洋工程學系", "2026-08", None),
            ("國立成功大學教學發展中心", "2026-06", None),
            ("國立臺灣大學", "2026-01", None),
            ("海軍軍官學校", "2024-03", "2026-02"),
        ) if locale == "zh" else (
            ("NCKU Department of Hydraulic and Ocean Engineering", "2026-08", None),
            ("NCKU Center for Teaching and Learning Development", "2026-06", None),
            ("National Taiwan University", "2026-01", None),
            ("R.O.C. Naval Academy", "2024-03", "2026-02"),
        )
        if len(experience_cards) != 4:
            errors.append(f"expected four research experience cards in {rel}")
        else:
            for card, (institution, start, end) in zip(experience_cards, expected_experience):
                if f"<h3>{institution}</h3>" not in card or f'datetime="{start}"' not in card:
                    errors.append(f"research experience order/date incorrect in {rel}: {institution}")
                if end and f'datetime="{end}"' not in card:
                    errors.append(f"research experience end date missing in {rel}: {institution}")
                if not end and ("現任" if locale == "zh" else "Present") not in card:
                    errors.append(f"research experience current-role label missing in {rel}: {institution}")
        for token in ('class="scroll-progress-fill"', 'class="back-to-top"', 'href="#top"', 'class="project-cta"', 'class="mobile-section-label"'):
            if token not in home:
                errors.append(f"missing scroll navigation or project CTA in {rel}: {token}")
        initial_label = "首頁" if locale == "zh" else "Home"
        if f'aria-atomic="true">{initial_label}</span>' not in home:
            errors.append(f"mobile section indicator not localized in {rel}")
        if home.count('class="project-cta"') != 1 or home.index('class="project-cta"') < home.index('class="projects-grid"'):
            errors.append(f"project CTA should appear once after project cards in {rel}")
        if 'href="#contact"' not in home.split('class="project-cta"', 1)[-1]:
            errors.append(f"project CTA must link to existing contact section in {rel}")
        naval_pm = "研究助理兼專案管理（PM）" if locale == "zh" else "Research Assistant &amp; Project Manager (PM)"
        if naval_pm not in home:
            errors.append(f"Naval Academy RA/PM title missing in {rel}")
        duties = ("水庫自動化報表", "台綜大教師研習營活動報到系統", "影片剪輯與配音") if locale == "zh" else ("automated reservoir reports", "faculty-camp check-in system", "video editing and voice-over")
        for token in duties:
            if token not in home:
                errors.append(f"NCKU research assistant duties missing in {rel}: {token}")
        expected = "船舶及海洋技術相關研究" if locale == "zh" else "Marine engineering and ocean technology research"
        if expected not in home:
            errors.append(f"NTU research assistant details missing in {rel}")
        if home.count('class="timeline-item"') != timeline_count:
            errors.append(f"achievement timeline does not cover all achievements exactly once in {rel}")
        if "achievements-mobile" in home or "achievements-desktop" in home:
            errors.append(f"retired responsive achievement containers remain in {rel}")
        disclosure = home.find('<details class="achievements-more">')
        for item in featured_items:
            title = escape(item["title"][locale])
            if disclosure < 0 or not 0 <= home.find(title) < disclosure:
                errors.append(f"featured achievement {title!r} is not visible before the disclosure in {rel}")
        remaining = timeline_count - featured
        label = f"查看其餘 {remaining} 筆事蹟" if locale == "zh" else f"View {remaining} more achievements"
        if f"<summary>{label}</summary>" not in home or home.count('class="achievements-more"') != 1:
            errors.append(f"accessible native achievement disclosure missing from {rel}")
        if "additional-work" in home or "secondary-project" in home:
            errors.append(f"retired standalone additional-work layout remains in {rel}")
        if "ncku-return-os" in home:
            errors.append(f"retired credit-map content remains in {rel}")
        if not (0 <= home.find("SELECTED WORK") < home.find("ACHIEVEMENTS") < home.find("EXPERIENCE")):
            errors.append(f"Selected Work must appear before Achievements and Experience in {rel}")
        if "https://yoya9933.page/ncku-credit-map/" not in home:
            errors.append(f"credit-map demo link missing from {rel}")
        if "vote.sharegift.tw" in home:
            errors.append(f"offline AutoVote portal must not be linked from {rel}")
        profile_src = "../assets/profile.webp" if locale == "en" else 'src="assets/profile.webp"'
        if profile_src not in home:
            errors.append(f"local profile photo missing from {rel}")
        if 'class="site-version"' not in home or f">v{VERSION}</a>" not in home:
            errors.append(f"visible website version missing from footer in {rel}")
        if 'href="/changelog/"' not in home:
            errors.append(f"footer version does not link to /changelog/ in {rel}")
        if home.count('class="copy-project-link"') != len(selected):
            errors.append(f"expected one copy-link button per project in {rel}")
        for project in selected:
            expected_url = DATA["site_url"].rstrip("/") + case_url(project, locale)
            card = home.split(f'data-project="{project["slug"]}"', 1)[-1].split("</article>", 1)[0]
            if f'data-copy-url="{expected_url}"' not in card or 'type="button" class="copy-project-link"' not in card:
                errors.append(f"copy-project-link missing or incorrect in {rel}: {project['slug']}")
            if f'data-project="{project["slug"]}"' not in home:
                errors.append(f"manifest-selected project {project['slug']} missing from {rel}")
            if case_url(project, locale) not in home:
                errors.append(f"case-study link for {project['slug']} missing from {rel}")
            if project.get("live") and project["live"] not in home:
                errors.append(f"live link for {project['slug']} missing from {rel}")
            if project.get("repo") and project["repo"] not in home:
                errors.append(f"repo link for {project['slug']} missing from {rel}")
            if project["title"][locale] not in home:
                errors.append(f"manifest title for {project['slug']} missing from {rel}")
            hint = project.get("demo_hint", {}).get(locale)
            if hint and f'<p class="project-demo-hint">{hint}</p>' not in home:
                errors.append(f"missing interaction hint for {project['slug']} in {rel}")
        expected_hints = sum(bool(p.get("demo_hint")) for p in selected)
        if home.count('class="project-demo-hint"') != expected_hints:
            errors.append(f"unexpected demo hints in {rel}")
        if DATA["selected_heading"][locale] not in home:
            errors.append(f"manifest-selected heading copy missing from {rel}")

    for project in PROJECTS:
        for locale in ("zh", "en"):
            case_path = case_output(project, locale)
            if not case_path.exists():
                continue
            case = case_path.read_text(encoding="utf-8")
            if project["slug"] == "autovote" and 'class="case-page autovote-page"' not in case:
                errors.append(f"AutoVote page-level font class missing: {case_path.relative_to(SITE)}")
            if f'data-project-actions="{project["slug"]}"' not in case:
                errors.append(f"manifest-driven project actions missing from {case_path.relative_to(SITE)}")
            expected_url = DATA["site_url"].rstrip("/") + case_url(project, locale)
            if case.count('class="copy-project-link"') != 1 or f'data-copy-url="{expected_url}"' not in case:
                errors.append(f"case study copy-link missing or incorrect: {case_path.relative_to(SITE)}")
            if f'data-case-facts="{project["slug"]}"' not in case:
                errors.append(f"case study missing project facts: {case_path.relative_to(SITE)}")
            if 'data-case-framing="' in case or "00 / Project framing" in case:
                errors.append(f"obsolete template appears in case study: {case_path.relative_to(SITE)}")
            if project.get("case_facts") is None:
                errors.append(f"{project['slug']} missing case_facts in data/projects.json")
            if project.get("live") and project["live"] not in case:
                errors.append(f"live URL from manifest missing: {case_path.relative_to(SITE)}")
            if project.get("repo") and project["repo"] not in case:
                errors.append(f"repo URL from manifest missing: {case_path.relative_to(SITE)}")
            if '"@type":"CreativeWork"' not in case or '"@type":"BreadcrumbList"' not in case:
                errors.append(f"project structured data missing from {case_path.relative_to(SITE)}")
            navigation = re.search(r'<nav class="case-pagination shell"[^>]*>(.*?)</nav>', case, re.S)
            if navigation is None:
                errors.append(f"case study pagination missing from {case_path.relative_to(SITE)}")
            else:
                nav_html = navigation.group(1)
                back_url = "/en/#projects" if locale == "en" else "/#projects"
                if f'class="case-pagination-back" href="{back_url}"' not in nav_html:
                    errors.append(f"case pagination missing return to project list: {case_path.relative_to(SITE)}")
                if case.index('class="case-pagination shell"') < case.index("</main>"):
                    errors.append(f"pagination must follow case content in {case_path.relative_to(SITE)}")
                position = selected_index[project["slug"]]
                for direction, adjacent_index in (("prev", position - 1), ("next", position + 1)):
                    links = re.findall(
                        rf'<a class="case-pagination-link case-pagination-link--{direction}" href="([^"]+)">(.*?)</a>',
                        nav_html, re.S,
                    )
                    adjacent = selected[adjacent_index] if 0 <= adjacent_index < len(selected) else None
                    if adjacent is None:
                        if links:
                            errors.append(f"unexpected {direction} link on {project['slug']} ({locale})")
                    elif len(links) != 1 or links[0][0] != case_url(adjacent, locale) or escape(adjacent["title"][locale]) not in links[0][1]:
                        errors.append(f"incorrect {direction} link on {project['slug']} ({locale})")

    for rel in ("index.html", "en/index.html"):
        home = (SITE / rel).read_text(encoding="utf-8")
        for section_id, variant in (("highlights", "achievements"), ("projects", "projects"), ("skills", "skills")):
            pattern = rf'<div class="section-band section-band--{variant}">\s*<section class="section shell" id="{section_id}"'
            if not re.search(pattern, home):
                errors.append(f"{rel}: missing color-band wrapper for #{section_id}")
        for token in (
            'name="author" content="Yu"', 'name="robots" content="index,follow"',
            'property="og:image:type" content="image/png"', 'property="og:image:width" content="1200"',
            'property="og:image:height" content="630"', 'rel="apple-touch-icon"', 'rel="manifest"',
        ):
            if token not in home:
                errors.append(f"{rel}: missing shared homepage metadata {token!r}")

    for rel in ("projects/shareholder-cms/index.html", "en/projects/shareholder-cms/index.html"):
        case_path = SITE / rel
        if case_path.exists():
            case = case_path.read_text(encoding="utf-8")
            if "shareholder-cms.webp" not in case or "shareholder-cms.png" not in case:
                errors.append(f"shareholder CMS case study lacks screenshot/OG assets: {rel}")

    sitemap_path = SITE / "sitemap.xml"
    if sitemap_path.exists():
        sitemap = sitemap_path.read_text(encoding="utf-8")
        for url in (DATA["site_url"] + "/", DATA["site_url"] + "/en/", DATA["site_url"] + "/contact/", DATA["site_url"] + "/en/contact/"):
            if url not in sitemap:
                errors.append(f"sitemap missing {url}")
        if "ncku-return-os" in sitemap or "/demos/" in sitemap:
            errors.append("sitemap contains retired or noindex content")

    robots_path = SITE / "robots.txt"
    if robots_path.exists():
        robots = robots_path.read_text(encoding="utf-8")
        for token in ("User-agent: *", "Allow: /", f"Sitemap: {DATA['site_url']}/sitemap.xml"):
            if token not in robots:
                errors.append(f"robots.txt missing {token!r}")

    demo = (SITE / "demos/event-checkin/index.html").read_text(encoding="utf-8") if (SITE / "demos/event-checkin/index.html").exists() else ""
    demo_js = (SITE / "demos/event-checkin/event-demo.js").read_text(encoding="utf-8") if (SITE / "demos/event-checkin/event-demo.js").exists() else ""
    if "LIVE DEMO" not in demo or "DEMO_MODE" not in demo_js:
        errors.append("event demo lacks live-demo markers")
    if "noindex,nofollow" not in demo:
        errors.append("event demo must remain excluded from indexing")
    if (SITE / "assets/main.js").exists():
        runtime_js = (SITE / "assets/main.js").read_text(encoding="utf-8")
        if "projectsGrid" in runtime_js or "shareholder-cms" in runtime_js:
            errors.append("runtime project injection fallback still exists")
        if "menu-toggle" not in runtime_js:
            errors.append("runtime missing menu-toggle behavior")
        if "window.innerWidth > 900" not in runtime_js:
            errors.append("menu reset breakpoint differs from the 900px CSS mobile nav")
        for token in ("mobile-section-label", "navigator.clipboard", "copy-project-link", "window.prompt"):
            if token not in runtime_js:
                errors.append(f"missing mobile indicator or copy-link behavior: {token}")
        for token in ("aria-current", "requestAnimationFrame", "scroll-progress-fill", "back-to-top"):
            if token not in runtime_js:
                errors.append(f"scroll-navigation script is missing {token}")
    if (SITE / "sitemap.xml").exists():
        sitemap = (SITE / "sitemap.xml").read_text(encoding="utf-8")
        for project in PROJECTS:
            for locale in ("zh", "en"):
                url = DATA["site_url"].rstrip("/") + case_url(project, locale)
                if url not in sitemap:
                    errors.append(f"manifest case URL missing from sitemap: {url}")
    old_demo = "https://chuhe-xiangqi-online.bowersbayley13783.chatgpt.site"
    for rel in ("index.html", "en/index.html"):
        home_path = SITE / rel
        if home_path.is_file() and old_demo in home_path.read_text(encoding="utf-8"):
            errors.append("retired chess demo URL leaked into rendered homepage")

    event_case = SITE / "projects/event-checkin/index.html"
    if event_case.is_file() and "24 筆示範名單" not in event_case.read_text(encoding="utf-8"):
        errors.append("Event check-in case study must present the demo roster")
    ai_case = SITE / "projects/ai-media-pipeline/index.html"
    if ai_case.is_file() and "品質門檻" not in ai_case.read_text(encoding="utf-8"):
        errors.append("AI media case study must present the quality gate")
    for token in ("臺灣綜合大學系統", "Taiwan Comprehensive University System"):
        if token in demo or token in demo_js:
            errors.append(f"event demo exposes production identity: {token!r}")

    errors.extend(reference_errors(SITE))
    errors.extend(seo_errors(SITE, DATA))
    errors.extend(performance_errors())
    errors.extend(observability_errors())
    errors.extend(a11y_errors(SITE))
    errors.extend(data_integrity_errors(DATA, SITE, ROOT / "data" / "case-studies"))
    errors.extend(link_health_errors(SITE))

    if errors:
        print("Site checks failed:")
        for error in errors:
            print(f"- {error}")
        return 1

    print(f"Site checks passed for v{VERSION}, {len(PROJECTS)} manifest projects and {len(html_files)} HTML files")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
