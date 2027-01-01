"""Shared paths and small parsing helpers for the portfolio build scripts."""
from __future__ import annotations

import hashlib
import json
import os
import re
import struct
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE = ROOT / "_site"
PROJECTS_PATH = ROOT / "data" / "projects.json"
SEMVER_RE = re.compile(r"\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?")


def load_projects() -> dict:
    return json.loads(PROJECTS_PATH.read_text(encoding="utf-8"))


def case_output(project: dict, locale: str, site: Path = SITE) -> Path:
    prefix = "en/" if locale == "en" else ""
    return site / prefix / "projects" / project["slug"] / "index.html"


def case_url(project: dict, locale: str) -> str:
    prefix = "/en" if locale == "en" else ""
    return f"{prefix}/projects/{project['slug']}/"


def project_image(project: dict) -> str:
    return f"{project['slug']}.webp"


def selected_projects(data: dict) -> list[dict]:
    return sorted(data["projects"], key=lambda project: project["order"])


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def png_dimensions(path: Path) -> tuple[int, int] | None:
    try:
        header = path.read_bytes()[:24]
    except OSError:
        return None
    if len(header) < 24 or header[:8] != b"\x89PNG\r\n\x1a\n" or header[12:16] != b"IHDR":
        return None
    width, height = struct.unpack(">II", header[16:24])
    return (width, height) if width > 0 and height > 0 else None


def webp_dimensions(path: Path) -> tuple[int, int] | None:
    try:
        with path.open("rb") as handle:
            header = handle.read(30)
    except OSError:
        return None
    if len(header) < 30 or header[:4] != b"RIFF" or header[8:12] != b"WEBP":
        return None
    chunk = header[12:16]
    if chunk == b"VP8X":
        width = 1 + int.from_bytes(header[24:27], "little")
        height = 1 + int.from_bytes(header[27:30], "little")
    elif chunk == b"VP8 ":
        if header[23:26] != b"\x9d\x01\x2a":
            return None
        width = int.from_bytes(header[26:28], "little") & 0x3FFF
        height = int.from_bytes(header[28:30], "little") & 0x3FFF
    elif chunk == b"VP8L":
        if header[20] != 0x2F:
            return None
        bits = int.from_bytes(header[21:25], "little")
        width = (bits & 0x3FFF) + 1
        height = ((bits >> 14) & 0x3FFF) + 1
    else:
        return None
    return (width, height) if width > 0 and height > 0 else None


def env_int(name: str) -> int | None:
    value = os.environ.get(name, "").strip()
    return int(value) if value.isdigit() else None


def expected_environment() -> str:
    explicit = os.environ.get("PORTFOLIO_ENVIRONMENT", "").strip()
    if explicit:
        return explicit
    if os.environ.get("GITHUB_REF") == "refs/heads/main":
        return "production"
    if os.environ.get("GITHUB_ACTIONS") == "true":
        return "ci"
    return "local"


def insert_before_head_end(text: str, fragment: str) -> str:
    if "</head>" not in text.lower():
        raise RuntimeError("HTML document has no </head>")
    match = re.search(r"</head\s*>", text, flags=re.IGNORECASE)
    assert match is not None
    return text[:match.start()] + fragment + text[match.start():]
