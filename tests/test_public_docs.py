"""Check that a reviewer can follow local links and reproduce the documented example."""

import json
import re
import tomllib
from pathlib import Path
from urllib.parse import unquote, urlsplit

from benchmark.check import EXAMPLE, compare, verify
from benchmark.corpus import ROOT


def test_repository_links_and_example_evidence():
    for doc in [*ROOT.glob("*.md"), *(ROOT / "docs").glob("*.md")]:
        content = doc.read_text("utf8")
        for href in re.findall(r'\]\(([^)]+)\)|(?:href|src)="([^"]+)"', content):
            url = urlsplit(href[0] or href[1])
            if not url.scheme and url.path:
                target = (doc.parent / unquote(url.path)).resolve()
                assert target.is_relative_to(ROOT) and target.is_file(), (doc, target)
    reports = [verify(ROOT / "reports" / uid / "report.json") for uid in EXAMPLE]
    delta = compare(*reports)
    docs = (ROOT / "docs" / "REGRESSION.md").read_text("utf8")
    findings = [row for row in delta["changes"] if row["new_critical"]]
    assert len(findings) == 3
    for row in findings:
        assert (
            f"| `{row['scenario_id']}` | {row['baseline']} | {row['candidate']} | {row['expected']} |"
        ) in docs


def test_release_versions_are_consistent():
    def read(path: str) -> str:
        return Path(ROOT, path).read_text(encoding="utf8")

    version = tomllib.loads(read("pyproject.toml"))["project"]["version"]
    assert version == json.loads(read("frontend/package.json"))["version"]
    assert f"version: {version}" in read("CITATION.cff")
    assert f"LioraBench@v{version}" in read("README.md")
    assert f"LioraBench@v{version}" in read("docs/REGRESSION.md")
    assert f"v{version}" in read("frontend/src/main.tsx")
    assert f'version="{version}"' in read("backend/api.py")
