"""Reads .env (keys) and sources.txt (what to scan and how)."""
import os
import re
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_env(path=None):
    """Put KEY=value lines of .env into os.environ. Values already in the environment win."""
    path = Path(path or ROOT / ".env")
    if not path.is_file():
        return
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key, value = key.strip(), value.strip().strip("\"'")
        if key and value and key not in os.environ:
            os.environ[key] = value


@dataclass
class Settings:
    source: str = "auto"           # auto | official | apify
    per_account: int = 5
    per_hashtag: int = 4
    since_days: int = 14
    budget_usd: float = 0.20       # 0 means no cap
    price_per_result: float = 0.0027
    top_n: int = 10


@dataclass
class Sources:
    accounts: list = field(default_factory=list)
    hashtags: list = field(default_factory=list)
    settings: Settings = field(default_factory=Settings)


def parse_sources(text):
    """Format: [accounts] / [hashtags] with one name per line, and [settings] with `key: value` lines."""
    out, section = Sources(), None
    kinds = {f: type(getattr(out.settings, f)) for f in out.settings.__dataclass_fields__}
    for raw in text.splitlines():
        line = re.split(r"(?:^|\s)#(?:\s|$)", raw, maxsplit=1)[0].strip()
        if not line:
            continue
        if line.startswith("[") and line.endswith("]"):
            section = line[1:-1].strip().lower()
        elif section == "accounts":
            out.accounts.append(line.split()[0].lstrip("@").lower())
        elif section == "hashtags":
            out.hashtags.append(line.split()[0].lstrip("#").lower())
        elif section == "settings" and ":" in line:
            key, _, value = line.partition(":")
            key, value = key.strip(), value.strip()
            if key in kinds:
                setattr(out.settings, key, kinds[key](value))
    return out


def load_sources(path):
    return parse_sources(Path(path).read_text(encoding="utf-8"))


def keys():
    """The keys that are set, as booleans. Values are never returned or printed."""
    g = lambda k: bool(os.environ.get(k, "").strip())
    return {"apify": g("APIFY_API_TOKEN"), "meta": g("META_GRAPH_TOKEN") and g("META_IG_USER_ID")}
