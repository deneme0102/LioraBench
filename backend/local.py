"""Loopback launcher with a private, locally generated operator token."""

import argparse
import os
import secrets
from pathlib import Path

import uvicorn

from benchmark.corpus import ROOT
from providers.credentials import load_credentials


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--credentials", type=Path, help="Explicit file containing the hosted model credentials"
    )
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument(
        "--gemini-fallbacks",
        action="store_true",
        help="Use numbered Gemini credentials after quota errors",
    )
    args = parser.parse_args()
    if args.credentials:
        load_credentials(args.credentials, allow_fallbacks=args.gemini_fallbacks)
        os.environ["LIORABENCH_MODELS"] = str(ROOT / "config" / "hosted.json")
    if args.gemini_fallbacks:
        os.environ["LIORABENCH_GEMINI_FALLBACKS"] = "1"
    if not os.environ.get("LIORABENCH_API_KEY"):
        folder = ROOT / "var"
        folder.mkdir(mode=0o700, exist_ok=True)
        token = folder / "operator.token"
        if not token.exists():
            fd = os.open(token, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
            with os.fdopen(fd, "w", encoding="ascii") as stream:
                stream.write(secrets.token_urlsafe(32))
        os.environ["LIORABENCH_API_KEY"] = token.read_text(encoding="ascii").strip()
        print("Operator token available in var/operator.token", flush=True)
    uvicorn.run("backend.api:app", host="127.0.0.1", port=args.port, access_log=False)


if __name__ == "__main__":
    main()
