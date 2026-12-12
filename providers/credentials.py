"""Read only supported variable names, without evaluating a user's .env file."""

import os
import re
from pathlib import Path

from providers.chat import GEMINI_ENDPOINT, NUMBERED, Profile


def load_credentials(path: Path, *, allow_fallbacks: bool = False) -> None:
    names = ["GEMINI_API_KEY", "NVIDIA_API_KEY"]
    if allow_fallbacks:
        names.extend(NUMBERED)
    values = {}
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        name, sep, raw = line.strip().removeprefix("export ").partition("=")
        name = name.strip()
        if not sep or name not in names:
            continue
        match = re.fullmatch(r"""\s*(['"]?)([A-Za-z0-9_./+=-]+)\1\s*(?:#.*)?""", raw)
        if match:
            values[name] = match[2]
    for name in names:
        # A named file is authoritative. Never fall through to an unrelated shell key.
        os.environ.pop(name, None)
    os.environ.update(values)


def quota_fallbacks(profile: Profile) -> tuple[str, ...]:
    if (
        profile.provider != "gemini"
        or profile.base_url != GEMINI_ENDPOINT
        or profile.key_env != "GEMINI_API_KEY"
    ):
        return ()
    seen = {os.getenv("GEMINI_API_KEY")}
    pool = []
    for name in NUMBERED:
        value = os.getenv(name)
        if value and value not in seen:
            pool.append(name)
            seen.add(value)
    return tuple(pool)
