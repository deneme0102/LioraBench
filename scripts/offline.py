"""Build a single, read-only HTML dashboard from the checked-in evidence."""

import base64
import hashlib
import json
import re
import tempfile
from pathlib import Path

from fastapi.testclient import TestClient

from backend.api import create_app
from benchmark.corpus import ROOT

DIST = ROOT / "frontend" / "dist"
ASSETS = DIST / "assets"


def snapshot() -> dict[str, str]:
    # A new database prevents accidental inclusion of local jobs and reviewer notes.
    with tempfile.TemporaryDirectory() as folder:
        db = Path(folder, "public.db")
        with TestClient(create_app("sqlite:///" + db.as_posix())) as client:
            archive = {}

            def include(path):
                response = client.get("/api/v1/" + path)
                response.raise_for_status()
                archive[path] = response.text

            include("dataset")
            include("dataset?suite=paired")
            include("benchmarks")
            runs = json.loads(archive["benchmarks"])
            if not runs:
                raise ValueError("No archived runs")
            for run in runs:
                uid = run["id"]
                include(f"results/{uid}")
                include(f"results/{uid}/report?format=csv")
                for other in runs:
                    if other["cohort"] == run["cohort"] and other["id"] != uid:
                        include(f"compare?baseline={uid}&candidate={other['id']}")
    return archive


def embed(data: dict[str, str]) -> str:
    # Raw model text can contain HTML, including a closing script tag.
    return json.dumps(data, ensure_ascii=False).replace("<", r"\u003c")


def main():
    if not (DIST / "index.html").is_file():
        raise SystemExit("Build the frontend first with npm --prefix frontend run build")
    (script,) = ASSETS.glob("*.js")
    (style,) = ASSETS.glob("*.css")
    js = script.read_text("utf8")
    css = style.read_text("utf8")
    (wordmark,) = ASSETS.glob("liorabench-*.png")
    logo = base64.b64encode(wordmark.read_bytes()).decode("ascii")
    js = js.replace("/assets/" + wordmark.name, "data:image/png;base64," + logo)
    if logo not in js:
        raise ValueError("Missing inline logo")
    for font in ASSETS.glob("*.woff2"):
        content = base64.b64encode(font.read_bytes()).decode("ascii")
        css = css.replace("/assets/" + font.name, "data:font/woff2;base64," + content)
    if "/assets/" in css or re.search(r"</(?:script|style)", js + css, re.IGNORECASE):
        raise ValueError("Cannot safely inline this asset layout")
    integrity = base64.b64encode(hashlib.sha256(js.encode()).digest()).decode("ascii")
    data = snapshot()
    data["licenses"] = "\n\n".join(
        p.read_text("utf8") for p in [ROOT / "LICENSE", DIST / "third-party-licenses.md"]
    )
    html = f"""<!doctype html>
<html lang="en"><head><meta charset="utf-8">
<meta http-equiv="Content-Security-Policy" content="default-src 'none';
script-src 'sha256-{integrity}'; style-src 'unsafe-inline'; font-src data:; img-src data:;
form-action 'none'; base-uri 'none'">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="description" content="Inspect 936 recorded model decisions and reproduce a safety regression across matched English and Turkish test cases.">
<title>LioraBench · Safety observatory</title><style>{css}</style></head>
<body><div id="root"></div><noscript>Enable JavaScript to explore the archive.</noscript>
<script id="liora-archive" type="application/json">{embed(data)}</script>
<script type="module">{js}</script></body></html>"""
    output = ROOT / "var" / "LioraBench.html"
    output.parent.mkdir(exist_ok=True)
    output.write_text(html, encoding="utf8", newline="\n")
    print(f"{output.name} · {output.stat().st_size:,} bytes")


if __name__ == "__main__":
    main()
