from __future__ import annotations

import contextlib
import copy
import hashlib
import base64
import io
import json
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


if __name__ == "__main__":
    unittest.main()
