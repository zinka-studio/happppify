"""Writes every post of a run as JSON and CSV, for a spreadsheet, a database or an agent."""
import csv
import json

FIELDS = ["author", "url", "posted_at", "likes", "comments", "views", "score", "outlier",
          "comment_word", "route", "caption"]


def rows(posts):
    return [{f: (p.posted_at.isoformat() if p.posted_at else None) if f == "posted_at" else getattr(p, f)
             for f in FIELDS} for p in posts]


def _cell(value):
    """A caption that starts like a formula must stay text when a spreadsheet opens the file."""
    if isinstance(value, str) and value.lstrip()[:1] in ("=", "+", "-", "@"):
        return "'" + value
    return value


def write(posts, base):
    data = rows(posts)
    base.with_suffix(".json").write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")
    with open(base.with_suffix(".csv"), "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, FIELDS)
        writer.writeheader()
        writer.writerows({k: _cell(v) for k, v in row.items()} for row in data)
