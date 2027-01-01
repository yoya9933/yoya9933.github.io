from __future__ import annotations

import contextlib
import copy
import hashlib
import base64
import io
import json
import shutil
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "scripts"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

import apply_csp  # noqa: E402
import build_manifest  # noqa: E402
import check_site  # noqa: E402
import common  # noqa: E402
import render_changelog  # noqa: E402
import render_site  # noqa: E402


def make_png(width: int, height: int) -> bytes:
    header = bytearray(24)
    header[0:8] = b"\x89PNG\r\n\x1a\n"
    header[8:12] = (13).to_bytes(4, "big")
    header[12:16] = b"IHDR"
    header[16:20] = struct.pack(">I", width)
    header[20:24] = struct.pack(">I", height)
    return bytes(header)


def make_webp(width: int, height: int, kind: str = "VP8X") -> bytes:
    data = bytearray(30)
    data[0:4] = b"RIFF"
    data[4:8] = (22).to_bytes(4, "little")
    data[8:12] = b"WEBP"
    data[12:16] = kind.encode("ascii")
    data[16:20] = (10).to_bytes(4, "little")
    if kind == "VP8X":
        data[24:27] = (width - 1).to_bytes(3, "little")
        data[27:30] = (height - 1).to_bytes(3, "little")
    elif kind == "VP8L":
        data[20] = 0x2F
        bits = (width - 1) | ((height - 1) << 14)
        data[21:25] = bits.to_bytes(4, "little")
    elif kind == "VP8 ":
        data[23:26] = b"\x9d\x01\x2a"
        data[26:28] = width.to_bytes(2, "little")
        data[28:30] = height.to_bytes(2, "little")
    return bytes(data)


SITE_URL = "https://yoya9933.page"
OG_IMAGE = SITE_URL + "/assets/og-image.png"


def seo_page(
    lang: str,
    canonical: str,
    alternates: list[tuple[str, str]],
    og_locale: str,
    *,
    jsonld: str | None = None,
    extra_head: str = "",
    body: str = "<h1>Heading</h1>",
    title: str = "Page title",
    description: str = "Page description",
) -> str:
    alt_html = "".join(
        f'<link rel="alternate" hreflang="{code}" href="{href}">' for code, href in alternates
    )
    if jsonld is None:
        jsonld = json.dumps(
            {
                "@context": "https://schema.org",
                "@type": "WebPage",
                "name": title,
                "url": canonical,
                "inLanguage": "en" if lang == "en" else "zh-Hant-TW",
            },
            ensure_ascii=False,
            separators=(",", ":"),
        )
    ld_html = f'<script type="application/ld+json">{jsonld}</script>' if jsonld else ""
    return (
        f'<!DOCTYPE html><html lang="{lang}"><head><meta charset="utf-8">'
        f"<title>{title}</title>"
        f'<meta name="description" content="{description}">'
        f'<link rel="canonical" href="{canonical}">{alt_html}'
        f'<meta property="og:type" content="website">'
        f'<meta property="og:locale" content="{og_locale}">'
        f'<meta property="og:title" content="{title}">'
        f'<meta property="og:description" content="{description}">'
        f'<meta property="og:url" content="{canonical}">'
        f'<meta property="og:image" content="{OG_IMAGE}">'
        f'<meta name="twitter:card" content="summary_large_image">'
        f'<meta name="twitter:title" content="{title}">'
        f'<meta name="twitter:description" content="{description}">'
        f'<meta name="twitter:image" content="{OG_IMAGE}">'
        f"{ld_html}{extra_head}</head><body>{body}</body></html>"
    )


def write_bilingual_home(site: Path) -> tuple[str, str]:
    zh_url, en_url = SITE_URL + "/", SITE_URL + "/en/"
    alternates = [("zh-Hant", zh_url), ("en", en_url), ("x-default", zh_url)]
    (site / "en").mkdir(parents=True, exist_ok=True)
    (site / "index.html").write_text(seo_page("zh-Hant-TW", zh_url, alternates, "zh_TW"), encoding="utf-8")
    (site / "en" / "index.html").write_text(seo_page("en", en_url, alternates, "en_US"), encoding="utf-8")
    return zh_url, en_url


class CommonDimensionTests(unittest.TestCase):
    def test_real_profile_webp_dimensions(self) -> None:
        self.assertEqual(common.webp_dimensions(ROOT / "assets" / "profile.webp"), (428, 592))

    def test_webp_chunk_variants(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            for kind in ("VP8X", "VP8L", "VP8 "):
                path = directory / f"sample-{kind.strip()}.webp"
                path.write_bytes(make_webp(1200, 630, kind))
                self.assertEqual(common.webp_dimensions(path), (1200, 630), kind)

    def test_invalid_and_truncated_webp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            self.assertIsNone(common.webp_dimensions(directory / "missing.webp"))
            bad = directory / "bad.webp"
            bad.write_bytes(b"RIFF" + b"\0" * 8)
            self.assertIsNone(common.webp_dimensions(bad))
            wrong = directory / "wrong.webp"
            wrong.write_bytes(b"NOTWEBP" + b"\0" * 30)
            self.assertIsNone(common.webp_dimensions(wrong))

    def test_png_dimensions(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.png"
            path.write_bytes(make_png(640, 480))
            self.assertEqual(common.png_dimensions(path), (640, 480))
            path.write_bytes(b"not a png")
            self.assertIsNone(common.png_dimensions(path))


class CspTests(unittest.TestCase):
    def test_sha256_source(self) -> None:
        body = "window.__x = 1;"
        expected = base64.b64encode(hashlib.sha256(body.encode("utf-8")).digest()).decode("ascii")
        self.assertEqual(apply_csp.sha256_source(body), f"'sha256-{expected}'")

    def test_inject_meta_is_idempotent_and_allowlists_inline_script(self) -> None:
        page = (
            '<!DOCTYPE html><html><head><meta charset="utf-8">'
            '<link rel="stylesheet" href="/assets/styles.css"></head><body>'
            '<script type="application/ld+json">{"name":"<test>"}</script>'
            '<script src="/assets/main.js" defer></script></body></html>'
        )
        once = apply_csp.inject_meta(page)
        twice = apply_csp.inject_meta(once)
        self.assertEqual(once, twice)
        self.assertEqual(once.count('http-equiv="Content-Security-Policy"'), 1)
        self.assertLess(once.index("Content-Security-Policy"), once.index('<link rel="stylesheet"'))
        match = apply_csp.CSP_META_RE.search(once)
        assert match is not None
        content = apply_csp.meta_content(match.group(0))
        assert content is not None
        self.assertIn(apply_csp.sha256_source('{"name":"<test>"}'), content)
        self.assertIn("connect-src 'none'", content)

    def test_meta_content_attribute_order_and_quotes(self) -> None:
        meta = (
            '<meta content="default-src \'none\'" '
            'http-equiv=\'Content-Security-Policy\'>'
        )
        self.assertEqual(apply_csp.meta_content(meta), "default-src 'none'")
        self.assertIsNone(apply_csp.meta_content('<meta charset="utf-8">'))

    def test_check_flags_protocol_relative_data_and_external_resources(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            (site / "assets").mkdir()
            (site / "assets" / "styles.css").write_text(
                "body { background: url(//cdn.example/x.png); }\n", encoding="utf-8"
            )
            (site / "assets" / "main.js").write_text("console.log('ok');\n", encoding="utf-8")
            page = (
                '<!DOCTYPE html><html lang="zh-Hant-TW"><head><meta charset="utf-8">'
                '<link rel="stylesheet" href="/assets/styles.css"></head><body>'
                '<img src="//cdn.example/a.png" alt="a">'
                '<img src="data:image/png;base64,AA==" alt="b">'
                '<script src="https://cdn.example/app.js"></script>'
                "</body></html>"
            )
            (site / "index.html").write_text(apply_csp.inject_meta(page), encoding="utf-8")
            original = apply_csp.SITE
            apply_csp.SITE = site
            try:
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    code = apply_csp.check()
            finally:
                apply_csp.SITE = original
            self.assertEqual(code, 1)
            report = output.getvalue()
            self.assertIn("unapproved img resource scheme 'data:'", report)
            self.assertIn("unapproved external img resource: //cdn.example/a.png", report)
            self.assertIn("unapproved external script resource: https://cdn.example/app.js", report)
            self.assertIn("unapproved external CSS resource: //cdn.example/x.png", report)

    def test_check_passes_clean_site(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            (site / "assets").mkdir()
            (site / "assets" / "styles.css").write_text("body { color: #111; }\n", encoding="utf-8")
            (site / "assets" / "main.js").write_text("console.log('ok');\n", encoding="utf-8")
            page = (
                '<!DOCTYPE html><html lang="zh-Hant-TW"><head><meta charset="utf-8">'
                '<link rel="stylesheet" href="/assets/styles.css"></head><body>'
                '<img src="/assets/logo.webp" alt="logo">'
                '<script src="/assets/main.js" defer></script>'
                "</body></html>"
            )
            (site / "index.html").write_text(apply_csp.inject_meta(page), encoding="utf-8")
            original = apply_csp.SITE
            apply_csp.SITE = site
            try:
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    code = apply_csp.check()
            finally:
                apply_csp.SITE = original
            self.assertEqual(code, 0, output.getvalue())


class CheckSiteTests(unittest.TestCase):
    def test_resolve_local_rejects_escapes(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp) / "site"
            (site / "assets").mkdir(parents=True)
            (site / "index.html").write_text("ok", encoding="utf-8")
            outside = Path(tmp) / "secret.txt"
            outside.write_text("secret", encoding="utf-8")
            source = site / "index.html"
            with self.assertRaises(ValueError):
                check_site.resolve_local(source, "../secret.txt", site)
            with self.assertRaises(ValueError):
                check_site.resolve_local(source, "/../secret.txt", site)
            self.assertEqual(
                check_site.resolve_local(source, "/assets/logo.webp", site),
                (site / "assets" / "logo.webp").resolve(),
            )
            self.assertIsNone(check_site.resolve_local(source, "https://example.com/x", site))
            self.assertIsNone(check_site.resolve_local(source, "mailto:a@example.com", site))

    def test_performance_errors_uses_pure_python_webp(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            (site / "assets" / "projects").mkdir(parents=True)
            (site / "en").mkdir()
            (site / "assets" / "projects" / "demo.png").write_bytes(make_png(1200, 630))
            (site / "assets" / "projects" / "demo.webp").write_bytes(make_webp(1200, 630))
            (site / "assets" / "profile.webp").write_bytes(make_webp(428, 592))
            (site / "index.html").write_text(
                '<img src="assets/profile.webp" width="428" height="592" decoding="async">'
                '<img src="assets/projects/demo.webp" width="1200" height="630" decoding="async">',
                encoding="utf-8",
            )
            (site / "en" / "index.html").write_text(
                '<img src="../assets/profile.webp" width="428" height="592" decoding="async">',
                encoding="utf-8",
            )
            (site / "assets" / "styles.css").write_text(
                ":focus-visible{} @media (prefers-reduced-motion: reduce){} "
                ".section-band--achievements .section-band--projects .section-band--skills",
                encoding="utf-8",
            )
            errors = check_site.performance_errors(site, [{"slug": "demo"}])
            self.assertEqual(errors, [])

            (site / "assets" / "projects" / "demo.webp").write_bytes(make_webp(640, 480))
            errors = check_site.performance_errors(site, [{"slug": "demo"}])
            self.assertTrue(any("PNG/WebP dimensions differ" in error for error in errors))


class RenderSiteTests(unittest.TestCase):
    def stage_cases(self, site: Path, data: dict) -> None:
        for project in data["projects"]:
            for locale in ("zh", "en"):
                target = common.case_output(project, locale, site)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("stub", encoding="utf-8")

    def test_validate_data_repo_passes_and_rejects_defects(self) -> None:
        data = render_site.load_projects()
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            self.stage_cases(site, data)
            render_site.validate_data(copy.deepcopy(data), site)

            missing_en = copy.deepcopy(data)
            missing_en["projects"][0]["card_description"]["en"] = "  "
            with self.assertRaises(RuntimeError):
                render_site.validate_data(missing_en, site)

            mismatched_tags = copy.deepcopy(data)
            mismatched_tags["projects"][0]["tags"]["en"].pop()
            with self.assertRaises(RuntimeError):
                render_site.validate_data(mismatched_tags, site)

            missing_fact = copy.deepcopy(data)
            del missing_fact["projects"][0]["case_facts"]["stack"]
            with self.assertRaises(RuntimeError):
                render_site.validate_data(missing_fact, site)

            missing_page = copy.deepcopy(data)
            missing_page["projects"][0]["case_page"]["zh"]["og_title"] = ""
            with self.assertRaises(RuntimeError):
                render_site.validate_data(missing_page, site)

            missing_caption = copy.deepcopy(data)
            visual = next(project for project in missing_caption["projects"] if project.get("case_visual"))
            visual["case_visual"]["caption"]["zh"] = ""
            with self.assertRaises(RuntimeError):
                render_site.validate_data(missing_caption, site)

            missing_case_file = copy.deepcopy(data)
            (site / "en" / "projects" / missing_case_file["projects"][0]["slug"] / "index.html").unlink()
            with self.assertRaises(RuntimeError):
                render_site.validate_data(missing_case_file, site)

    def test_inject_footer_is_idempotent_and_localized(self) -> None:
        page = (
            '<!DOCTYPE html><html lang="en"><head></head><body>'
            '<footer class="site-footer"><div class="shell footer-inner">'
            '<span>© 2026</span></div></footer></body></html>'
        )
        once = render_site.inject_footer(page, "1.8.46", "a" * 40)
        self.assertEqual(once.count('class="site-version"'), 1)
        self.assertIn('role="group" aria-label="Website version"', once)
        self.assertIn(">v1.8.46</a>", once)
        self.assertIn(">aaaaaaa</a>", once)
        twice = render_site.inject_footer(once, "1.9.0", "b" * 40)
        self.assertEqual(twice.count('class="site-version"'), 1)
        self.assertIn(">v1.9.0</a>", twice)
        self.assertNotIn("v1.8.46", twice)
        self.assertNotIn("aaaaaaa", twice)
        self.assertEqual(twice.count("</span></div></footer>"), 1)

        zh_page = page.replace('lang="en"', 'lang="zh-Hant-TW"')
        zh_footer = render_site.inject_footer(zh_page, "1.8.46", "local")
        self.assertIn('aria-label="網站版本"', zh_footer)
        self.assertIn(">local</a>", zh_footer)

    def test_strip_site_version_handles_nested_spans(self) -> None:
        text = (
            '<span class="site-version" role="group">v1'
            '<span aria-hidden="true">·</span><a href="#">x</a></span>tail'
        )
        stripped = render_site.strip_site_version(text)
        self.assertEqual(stripped, "tail")

    def test_ensure_accessibility_adds_skip_link_and_main_id(self) -> None:
        page = '<html lang="en"><body><main class="case-content shell"><p>x</p></main></body></html>'
        output = render_site.ensure_accessibility(page)
        self.assertIn('class="skip-link" href="#main"', output)
        self.assertIn("Skip to main content", output)
        self.assertRegex(output, r'<main\b[^>]*\bid="main"')
        self.assertEqual(output.count('id="main"'), 1)
        self.assertEqual(render_site.ensure_accessibility(output), output)

        other_id = render_site.ensure_accessibility(
            '<html><body><main id="content" class="shell"></main></body></html>'
        )
        self.assertEqual(other_id.count('id="main"'), 1)
        self.assertNotIn('id="content"', other_id)

    def test_ensure_image_dimensions_sets_attrs_and_self_closing_tags(self) -> None:
        text = (
            '<img src="../../assets/projects/demo.webp" width="1" height="2" decoding="sync">'
            '<img src="../../../assets/projects/other.webp"/>'
        )
        output = render_site.ensure_image_dimensions(text, {"demo": (640, 480)})
        self.assertIn('width="640"', output)
        self.assertIn('height="480"', output)
        self.assertIn('width="1200"', output)
        self.assertIn('height="720"', output)
        self.assertEqual(output.count('decoding="async"'), 2)
        self.assertNotIn('decoding="sync"', output)
        self.assertIn('decoding="async"/>', output)

    def test_version_helpers_are_idempotent_and_preserve_fragments(self) -> None:
        page = '<html><head><meta charset="utf-8"></head><body></body></html>'
        once = render_site.ensure_version_meta(page, "1.8.46")
        self.assertEqual(render_site.ensure_version_meta(once, "1.8.46"), once)
        self.assertEqual(once.count('name="application-version"'), 1)

        text = (
            '<link href="assets/styles.css?v=old">'
            '<script src="../assets/main.js#section"></script>'
            '<a href="https://example.com/file.css">external</a>'
        )
        versioned = render_site.version_asset_refs(text, "1.8.46")
        self.assertIn('href="assets/styles.css?v=1.8.46"', versioned)
        self.assertIn('src="../assets/main.js?v=1.8.46#section"', versioned)
        self.assertIn('href="https://example.com/file.css"', versioned)


class ChangelogAndManifestTests(unittest.TestCase):
    def test_changelog_inline_escapes_html_and_renders_code(self) -> None:
        self.assertEqual(
            render_changelog.inline("<b>`x`&"),
            "&lt;b&gt;<code>x</code>&amp;",
        )

    def test_manifest_check_rejects_unsafe_paths(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp) / "_site"
            site.mkdir()
            (site / "index.html").write_text("ok", encoding="utf-8")
            version = {
                "version": "1.8.46",
                "commit": "local",
                "build_time": "2027-01-01T00:00:00+08:00",
                "environment": "local",
            }
            version_path = site / "version.json"
            version_path.write_text(json.dumps(version), encoding="utf-8")
            manifest_path = site / "build-manifest.json"
            manifest = {
                **version,
                "file_count": 1,
                "total_bytes": 2,
                "files": [{"path": "../outside.txt", "bytes": 0, "sha256": "x"}],
            }
            manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
            original = (build_manifest.SITE, build_manifest.MANIFEST_PATH, build_manifest.VERSION_PATH)
            build_manifest.SITE = site
            build_manifest.MANIFEST_PATH = manifest_path
            build_manifest.VERSION_PATH = version_path
            try:
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    code = build_manifest.check()
            finally:
                build_manifest.SITE, build_manifest.MANIFEST_PATH, build_manifest.VERSION_PATH = original
            self.assertEqual(code, 1)
            self.assertIn("unsafe manifest path", output.getvalue())


class SeoValidationTests(unittest.TestCase):
    def seo(self, site: Path) -> list[str]:
        return check_site.seo_errors(site, {"site_url": SITE_URL, "projects": []})

    def test_valid_bilingual_site_and_noindex_page_pass(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            zh_url, en_url = write_bilingual_home(site)
            (site / "404.html").write_text(
                '<!DOCTYPE html><html lang="zh-Hant-TW"><head><meta charset="utf-8">'
                '<title>404</title><meta name="robots" content="noindex"></head>'
                '<body><h1>404</h1></body></html>',
                encoding="utf-8",
            )
            self.assertEqual(self.seo(site), [])
            self.assertTrue(zh_url.endswith("/") and en_url.endswith("/en/"))

    def test_detects_missing_and_broken_bilingual_hreflang(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            zh_url, en_url = write_bilingual_home(site)
            alternates = [("zh-Hant", zh_url), ("en", en_url), ("x-default", zh_url)]
            without_xdefault = [pair for pair in alternates if pair[0] != "x-default"]
            (site / "index.html").write_text(
                seo_page("zh-Hant-TW", zh_url, without_xdefault, "zh_TW"), encoding="utf-8"
            )
            self.assertTrue(any("missing hreflang=x-default" in error for error in self.seo(site)))

            wrong_en = [("zh-Hant", zh_url), ("en", zh_url), ("x-default", zh_url)]
            (site / "index.html").write_text(
                seo_page("zh-Hant-TW", zh_url, wrong_en, "zh_TW"), encoding="utf-8"
            )
            self.assertTrue(
                any("missing hreflang=en link" in error for error in self.seo(site))
            )

            (site / "index.html").write_text(
                seo_page("zh-Hant-TW", zh_url, alternates, "zh_TW"), encoding="utf-8"
            )
            (site / "en" / "index.html").unlink()
            errors = self.seo(site)
            self.assertIn("en/index.html: missing bilingual counterpart page", errors)

    def test_detects_canonical_og_and_language_defects(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            zh_url, en_url = write_bilingual_home(site)
            alternates = [("zh-Hant", zh_url), ("en", en_url), ("x-default", zh_url)]
            valid_zh = seo_page("zh-Hant-TW", zh_url, alternates, "zh_TW")
            valid_en = seo_page("en", en_url, alternates, "en_US")

            (site / "index.html").write_text(
                valid_zh.replace('<meta property="og:description"', '<meta property="og:missing"'),
                encoding="utf-8",
            )
            errors = self.seo(site)
            self.assertTrue(any("og:description" in error for error in errors))

            (site / "index.html").write_text(valid_zh, encoding="utf-8")
            (site / "en" / "index.html").write_text(
                valid_en.replace(f'href="{en_url}"', f'href="{zh_url}"', 1), encoding="utf-8"
            )
            errors = self.seo(site)
            self.assertTrue(any("canonical must be" in error for error in errors))

            (site / "en" / "index.html").write_text(
                valid_en.replace(f'rel="canonical" href="{en_url}"', 'rel="canonical" href="https://evil.example/en/"'),
                encoding="utf-8",
            )
            errors = self.seo(site)
            self.assertTrue(any("canonical is not an absolute site URL" in error for error in errors))

            (site / "en" / "index.html").write_text(
                valid_en.replace('lang="en"', 'lang="fr"'), encoding="utf-8"
            )
            errors = self.seo(site)
            self.assertTrue(any("unsupported <html lang>" in error for error in errors))

    def test_detects_heading_and_json_ld_defects(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            zh_url, en_url = write_bilingual_home(site)
            alternates = [("zh-Hant", zh_url), ("en", en_url), ("x-default", zh_url)]

            (site / "index.html").write_text(
                seo_page("zh-Hant-TW", zh_url, alternates, "zh_TW", body="<h1>A</h1><h1>B</h1>"),
                encoding="utf-8",
            )
            self.assertTrue(any("expected exactly one <h1>, found 2" in error for error in self.seo(site)))

            (site / "index.html").write_text(
                seo_page("zh-Hant-TW", zh_url, alternates, "zh_TW", jsonld="{not-json"),
                encoding="utf-8",
            )
            self.assertTrue(any("invalid JSON-LD" in error for error in self.seo(site)))

            (site / "index.html").write_text(
                seo_page(
                    "zh-Hant-TW",
                    zh_url,
                    alternates,
                    "zh_TW",
                    jsonld='{"@context":"https://schema.org","name":"missing type"}',
                ),
                encoding="utf-8",
            )
            self.assertTrue(any("JSON-LD node is missing @type" in error for error in self.seo(site)))

            (site / "index.html").write_text(
                seo_page("zh-Hant-TW", zh_url, alternates, "zh_TW", jsonld=""), encoding="utf-8"
            )
            self.assertTrue(any("missing JSON-LD structured data" in error for error in self.seo(site)))

            (site / "index.html").write_text(
                seo_page(
                    "zh-Hant-TW",
                    zh_url,
                    alternates,
                    "zh_TW",
                    jsonld='{"@context":"https://schema.org","@graph":[{"@type":"WebPage","inLanguage":"en"}]}',
                ),
                encoding="utf-8",
            )
            self.assertTrue(any("JSON-LD inLanguage" in error for error in self.seo(site)))

    def test_noindex_page_with_canonical_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            write_bilingual_home(site)
            (site / "404.html").write_text(
                f'<!DOCTYPE html><html lang="zh-Hant-TW"><head><meta charset="utf-8">'
                f'<title>404</title><meta name="robots" content="noindex">'
                f'<link rel="canonical" href="{SITE_URL}/404.html"></head>'
                f"<body><h1>404</h1></body></html>",
                encoding="utf-8",
            )
            self.assertTrue(
                any("noindex page must not declare a canonical URL" in error for error in self.seo(site))
            )


class ReferenceAndImageTests(unittest.TestCase):
    def test_reference_errors_flags_broken_escaping_and_unversioned_assets(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            (site / "assets").mkdir()
            (site / "assets" / "styles.css").write_text("body{}\n", encoding="utf-8")
            (site / "assets" / "app.js").write_text("console.log('ok');\n", encoding="utf-8")
            good = (
                '<html><head><link rel="stylesheet" href="/assets/styles.css?v=1.2.3">'
                '<script src="assets/app.js?v=1.2.3#tail"></script></head>'
                '<body><a href="#top">top</a><a href="mailto:a@example.com">mail</a></body></html>'
            )
            (site / "index.html").write_text(good, encoding="utf-8")
            self.assertEqual(check_site.reference_errors(site, "1.2.3"), [])

            bad = (
                '<html><head><link rel="stylesheet" href="/assets/styles.css">'
                '<script src="/assets/missing.js?v=1.2.3"></script></head>'
                '<body><img src="/assets/absent.png" alt="x">'
                '<a href="../outside.txt">escape</a></body></html>'
            )
            (site / "index.html").write_text(bad, encoding="utf-8")
            errors = check_site.reference_errors(site, "1.2.3")
            self.assertTrue(any("not cache-busted with v=1.2.3" in error for error in errors))
            self.assertTrue(any("broken local reference" in error and "missing.js" in error for error in errors))
            self.assertTrue(any("broken local reference" in error and "absent.png" in error for error in errors))
            self.assertTrue(any("escapes site root" in error and "../outside.txt" in error for error in errors))

    def test_performance_errors_flags_missing_async_and_dimension_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            (site / "assets" / "projects").mkdir(parents=True)
            (site / "assets" / "projects" / "demo.png").write_bytes(make_png(1200, 630))
            (site / "assets" / "projects" / "demo.webp").write_bytes(make_webp(1200, 630))
            (site / "assets" / "profile.webp").write_bytes(make_webp(428, 592))
            (site / "index.html").write_text(
                '<img src="assets/profile.webp" width="428" height="592" decoding="async">'
                '<img src="assets/projects/demo.webp" width="640" height="480">',
                encoding="utf-8",
            )
            (site / "assets" / "styles.css").write_text(
                ":focus-visible{} @media (prefers-reduced-motion: reduce){} "
                ".section-band--achievements .section-band--projects .section-band--skills",
                encoding="utf-8",
            )
            errors = check_site.performance_errors(site, [{"slug": "demo"}])
            self.assertTrue(any("intrinsic dimensions mismatch" in error for error in errors))
            self.assertTrue(any("async decoding missing" in error for error in errors))


class ChangelogRendererTests(unittest.TestCase):
    SAMPLE = (
        "# Changelog\n\n"
        "## v2.0.0 — 2027-01-02\n\n"
        "Release <b>summary</b> & notes.\n\n"
        "- Added `<code>` and <script>alert(1)</script>\n"
        "- Second item\n\n"
        "## v1.9.0 — 2027-01-01\n"
    )

    def patch(self, directory: Path, changelog: str, version: str) -> tuple[Path, Path]:
        changelog_path = directory / "CHANGELOG.md"
        version_path = directory / "VERSION"
        changelog_path.write_text(changelog, encoding="utf-8")
        version_path.write_text(version + "\n", encoding="utf-8")
        return changelog_path, version_path

    @contextlib.contextmanager
    def config(self, changelog: str, version: str, site: Path | None = None):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            changelog_path, version_path = self.patch(directory, changelog, version)
            original = (
                render_changelog.CHANGELOG,
                render_changelog.VERSION_FILE,
                render_changelog.SITE,
            )
            render_changelog.CHANGELOG = changelog_path
            render_changelog.VERSION_FILE = version_path
            if site is not None:
                render_changelog.SITE = site
            try:
                yield directory
            finally:
                (
                    render_changelog.CHANGELOG,
                    render_changelog.VERSION_FILE,
                    render_changelog.SITE,
                ) = original

    def test_parse_releases_reads_notes_bullets_and_empty_release(self) -> None:
        with self.config(self.SAMPLE, "2.0.0"):
            releases = render_changelog.parse_releases()
        self.assertEqual([release["version"] for release in releases], ["2.0.0", "1.9.0"])
        self.assertEqual([release["date"] for release in releases], ["2027-01-02", "2027-01-01"])
        self.assertEqual(releases[0]["paragraphs"], ["Release <b>summary</b> & notes."])
        self.assertEqual(len(releases[0]["items"]), 2)
        self.assertEqual(releases[1]["paragraphs"], [])
        self.assertEqual(releases[1]["items"], [])

    def test_inline_escapes_malicious_characters(self) -> None:
        rendered = render_changelog.inline('<img src=x onerror="alert(1)"> & `a<b>c`')
        self.assertNotIn("<img", rendered)
        self.assertIn("&lt;img src=x onerror=&quot;alert(1)&quot;&gt;", rendered)
        self.assertIn("<code>a&lt;b&gt;c</code>", rendered)
        self.assertIn("&amp;", rendered)

    def test_release_notes_validates_version_and_empty_sections(self) -> None:
        with self.config(self.SAMPLE, "2.0.0"):
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                render_changelog.release_notes()
            notes = output.getvalue()
            self.assertIn("## Yu Portfolio v2.0.0", notes)
            self.assertIn("Release <b>summary</b> & notes.", notes)
            self.assertIn("Changelog: https://yoya9933.page/changelog/", notes)

        with self.config(self.SAMPLE, "9.9.9"):
            with self.assertRaises(SystemExit):
                render_changelog.release_notes()
        with self.config(self.SAMPLE, "not-semver"):
            with self.assertRaises(SystemExit):
                render_changelog.release_notes()
        with self.config("## v2.0.0 — 2027-01-02\n\n## v1.9.0 — 2027-01-01\n- x\n", "2.0.0"):
            with self.assertRaises(SystemExit):
                render_changelog.release_notes()

    def test_parse_releases_rejects_malformed_and_duplicate_headings(self) -> None:
        cases = (
            ("## v1.2 — 2027-01-01\n- bad semver\n", "malformed release heading"),
            ("## v1.2.0 — 2027/01/01\n- bad date\n", "malformed release heading"),
            ("## v1.2.0 — 2027-01-01\n- a\n## v1.2.0 — 2026-12-31\n- b\n", "duplicate release versions"),
            ("# Changelog\nNo releases here.\n", "does not contain any release headings"),
        )
        for changelog, expected in cases:
            with self.subTest(expected=expected):
                with self.config(changelog, "1.2.0"):
                    with self.assertRaises(RuntimeError) as raised:
                        render_changelog.parse_releases()
                    self.assertIn(expected, str(raised.exception))

    def test_render_page_has_bilingual_safe_metadata_and_valid_json_ld(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            with self.config(self.SAMPLE, "2.0.0", site=site):
                target, html, count = render_changelog.render_page()
            self.assertEqual(target, site / "changelog" / "index.html")
            self.assertEqual(count, 2)
            parser = check_site.SeoParser()
            parser.feed(html)
            self.assertEqual(parser.html_langs, ["zh-Hant-TW"])
            self.assertEqual(parser.h1_count, 1)
            self.assertEqual(parser.canonicals, [SITE_URL + "/changelog/"])
            self.assertEqual(dict(parser.alternates), {"x-default": SITE_URL + "/changelog/"})
            self.assertIn("&lt;script&gt;alert(1)&lt;/script&gt;", html)
            self.assertNotIn("<script>alert(1)</script>", html)
            self.assertIn("/releases/tag/v2.0.0", html)
            self.assertIn("/compare/v1.9.0...v2.0.0", html)
            self.assertIn(">v2.0.0</h2>", html)
            self.assertIn('href="#main"', html)
            self.assertRegex(html, r'<main\b[^>]*id="main"')
            self.assertEqual(len(parser.json_ld), 1)
            payload = json.loads(parser.json_ld[0])
            self.assertEqual(payload["@context"], "https://schema.org")
            self.assertEqual(payload["@type"], "CollectionPage")
            self.assertEqual(payload["inLanguage"], "zh-Hant-TW")


class BuildManifestTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = tempfile.TemporaryDirectory()
        self.site = Path(self.tmp.name)
        self.version_path = self.site / "version.json"
        self.manifest_path = self.site / "build-manifest.json"
        self.version_path.write_text(
            json.dumps(
                {
                    "version": "1.2.3",
                    "commit": "local",
                    "build_time": "2027-01-01T00:00:00+08:00",
                    "environment": "local",
                }
            ),
            encoding="utf-8",
        )
        self.original = (
            build_manifest.SITE,
            build_manifest.MANIFEST_PATH,
            build_manifest.VERSION_PATH,
        )
        build_manifest.SITE = self.site
        build_manifest.MANIFEST_PATH = self.manifest_path
        build_manifest.VERSION_PATH = self.version_path

    def tearDown(self) -> None:
        (
            build_manifest.SITE,
            build_manifest.MANIFEST_PATH,
            build_manifest.VERSION_PATH,
        ) = self.original
        self.tmp.cleanup()

    def run_check(self) -> tuple[int, str]:
        output = io.StringIO()
        with contextlib.redirect_stdout(output), contextlib.redirect_stderr(output):
            code = build_manifest.check()
        return code, output.getvalue()

    def test_build_then_check_passes_and_detects_tampering(self) -> None:
        (self.site / "a.html").write_text("alpha", encoding="utf-8")
        (self.site / "assets").mkdir()
        (self.site / "assets" / "b.txt").write_text("beta!", encoding="utf-8")
        build_manifest.build()
        manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        self.assertEqual(manifest["file_count"], 3)
        self.assertEqual(manifest["total_bytes"], sum(len(part) for part in ("alpha", "beta!", self.version_path.read_text(encoding="utf-8"))))
        self.assertEqual(sorted(entry["path"] for entry in manifest["files"]), ["a.html", "assets/b.txt", "version.json"])
        code, output = self.run_check()
        self.assertEqual(code, 0, output)
        self.assertIn("Build manifest checks passed for 3 files", output)

        (self.site / "assets" / "b.txt").write_text("changed", encoding="utf-8")
        code, output = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("size mismatch for assets/b.txt", output)
        self.assertIn("SHA-256 mismatch for assets/b.txt", output)

    def test_check_rejects_missing_unexpected_and_malformed_metadata(self) -> None:
        (self.site / "a.html").write_text("alpha", encoding="utf-8")
        build_manifest.build()
        (self.site / "extra.txt").write_text("extra", encoding="utf-8")
        code, output = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("file missing from manifest: extra.txt", output)
        self.assertIn("manifest file_count is incorrect", output)

        (self.site / "extra.txt").unlink()
        manifest = json.loads(self.manifest_path.read_text(encoding="utf-8"))
        manifest["total_bytes"] += 1
        self.manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        code, output = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("manifest total_bytes is incorrect", output)

        manifest["total_bytes"] -= 1
        manifest["commit"] = "f" * 40
        self.manifest_path.write_text(json.dumps(manifest), encoding="utf-8")
        code, output = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("manifest commit does not match version.json", output)

        self.manifest_path.write_text("{broken", encoding="utf-8")
        code, output = self.run_check()
        self.assertEqual(code, 1)
        self.assertIn("unreadable metadata", output)

        self.manifest_path.unlink()
        code, output = self.run_check()
        self.assertEqual(code, 2)
        self.assertIn("build-manifest.json is missing", output)

    def test_build_requires_version_json(self) -> None:
        self.version_path.unlink()
        with self.assertRaises(RuntimeError):
            build_manifest.build()


class DemoStaticTests(unittest.TestCase):
    DEMOS = ("event-checkin", "ai-media-pipeline")

    def test_demo_pages_are_noindex_single_h1_static_pages(self) -> None:
        for demo in self.DEMOS:
            with self.subTest(demo=demo):
                path = ROOT / "demos" / demo / "index.html"
                text = path.read_text(encoding="utf-8")
                parser = check_site.SeoParser()
                parser.feed(text)
                self.assertEqual(parser.html_langs, ["zh-Hant-TW"])
                self.assertEqual(parser.h1_count, 1)
                self.assertTrue(any("noindex" in value.lower() for value in parser.robots))
                self.assertEqual(parser.canonicals, [])
                refs = check_site.RefParser()
                refs.feed(text)
                for _, ref in refs.refs:
                    try:
                        target = check_site.resolve_local(path, ref, ROOT)
                    except ValueError as exc:
                        self.fail(f"{demo}: {exc}")
                    if target is not None:
                        self.assertTrue(target.exists(), f"{demo}: broken reference {ref}")

    def test_demo_assets_stay_offline_and_exclude_production_identity(self) -> None:
        event_html = (ROOT / "demos" / "event-checkin" / "index.html").read_text(encoding="utf-8")
        event_js = (ROOT / "demos" / "event-checkin" / "event-demo.js").read_text(encoding="utf-8")
        self.assertIn("LIVE DEMO", event_html)
        self.assertIn("DEMO_MODE", event_js)
        for token in ("臺灣綜合大學系統", "Taiwan Comprehensive University System"):
            self.assertNotIn(token, event_html)
            self.assertNotIn(token, event_js)

        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            for demo in self.DEMOS:
                shutil.copytree(ROOT / "demos" / demo, site / "demos" / demo)
            for html_path in sorted(site.rglob("*.html")):
                html_path.write_text(
                    apply_csp.inject_meta(html_path.read_text(encoding="utf-8")), encoding="utf-8"
                )
            original = apply_csp.SITE
            apply_csp.SITE = site
            try:
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    code = apply_csp.check()
            finally:
                apply_csp.SITE = original
            self.assertEqual(code, 0, output.getvalue())


class RenderSiteSeoTests(unittest.TestCase):
    def test_render_case_page_emits_complete_bilingual_metadata(self) -> None:
        data = render_site.load_projects()
        project = data["projects"][0]
        slug = project["slug"]
        zh_url = SITE_URL + f"/projects/{slug}/"
        en_url = SITE_URL + f"/en/projects/{slug}/"
        alternates = {"zh-Hant": zh_url, "en": en_url, "x-default": zh_url}
        for locale, lang, url, og_locale in (
            ("zh", "zh-Hant-TW", zh_url, "zh_TW"),
            ("en", "en", en_url, "en_US"),
        ):
            with self.subTest(locale=locale):
                html = render_site.render_case_page(project, locale, data)
                parser = check_site.SeoParser()
                parser.feed(html)
                self.assertEqual(parser.html_langs, [lang])
                self.assertEqual(parser.h1_count, 1)
                self.assertEqual(parser.canonicals, [url])
                self.assertEqual(dict(parser.alternates), alternates)
                self.assertEqual(parser.og.get("og:url"), [url])
                self.assertEqual(parser.og.get("og:locale"), [og_locale])
                self.assertTrue(parser.og.get("og:title", [""])[0])
                self.assertTrue(parser.og.get("og:description", [""])[0])
                self.assertTrue(parser.og.get("og:image", [""])[0])
                self.assertEqual(parser.twitter.get("twitter:title"), parser.og.get("og:title"))
                self.assertEqual(parser.twitter.get("twitter:description"), parser.og.get("og:description"))
                self.assertEqual(parser.twitter.get("twitter:image"), parser.og.get("og:image"))

    def test_transform_completes_contact_metadata_and_json_ld_idempotently(self) -> None:
        data = render_site.load_projects()
        page = (
            '<!DOCTYPE html><html lang="zh-Hant-TW" data-theme="light"><head><meta charset="utf-8">'
            "<title>Contact｜Yu</title>"
            '<meta name="description" content="聯絡 Yu 的公開入口。">'
            f'<link rel="canonical" href="{SITE_URL}/contact/">'
            f'<meta property="og:type" content="website">'
            f'<meta property="og:title" content="Contact｜Yu">'
            f'<meta property="og:image" content="{OG_IMAGE}">'
            '<link rel="stylesheet" href="../assets/styles.css"></head>'
            '<body class="case-page"><main class="case-content shell"><h1>Contact</h1></main></body></html>'
        )
        with tempfile.TemporaryDirectory() as tmp:
            site = Path(tmp)
            (site / "contact").mkdir()
            (site / "en" / "contact").mkdir(parents=True)
            zh_file = site / "contact" / "index.html"
            en_file = site / "en" / "contact" / "index.html"
            zh_file.write_text(page, encoding="utf-8")
            en_file.write_text(
                page.replace('lang="zh-Hant-TW"', 'lang="en"')
                .replace(f"{SITE_URL}/contact/", f"{SITE_URL}/en/contact/"),
                encoding="utf-8",
            )
            transformed = render_site.transform(
                zh_file, page, data={"site_url": SITE_URL, "projects": data["projects"]}, dimensions={}, site=site
            )
            self.assertEqual(
                render_site.transform(
                    zh_file,
                    transformed,
                    data={"site_url": SITE_URL, "projects": data["projects"]},
                    dimensions={},
                    site=site,
                ),
                transformed,
            )
        parser = check_site.SeoParser()
        parser.feed(transformed)
        self.assertEqual(parser.h1_count, 1)
        self.assertEqual(parser.og.get("og:description"), ["聯絡 Yu 的公開入口。"])
        self.assertEqual(parser.og.get("og:url"), [f"{SITE_URL}/contact/"])
        self.assertEqual(parser.og.get("og:locale"), ["zh_TW"])
        self.assertEqual(
            dict(parser.alternates),
            {
                "zh-Hant": f"{SITE_URL}/contact/",
                "en": f"{SITE_URL}/en/contact/",
                "x-default": f"{SITE_URL}/contact/",
            },
        )
        self.assertEqual(parser.twitter.get("twitter:title"), parser.og.get("og:title"))
        self.assertEqual(parser.twitter.get("twitter:image"), parser.og.get("og:image"))
        self.assertEqual(len(parser.json_ld), 1)
        payload = json.loads(parser.json_ld[0])
        self.assertEqual(payload["@type"], "ContactPage")
        self.assertEqual(payload["url"], f"{SITE_URL}/contact/")
        self.assertEqual(payload["inLanguage"], "zh-Hant-TW")
        self.assertIn('class="skip-link" href="#main"', transformed)
        self.assertRegex(transformed, r'<main\b[^>]*id="main"')


if __name__ == "__main__":
    unittest.main()
