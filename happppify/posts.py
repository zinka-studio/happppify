"""One post shape for both routes, and the engagement number used to compare posts."""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass

_WORD = re.compile(
    r"(?:comment|type|reply|dm)\s+[\"'“”]?([A-Za-z0-9][\w-]{1,24})"
    r"|(?:תגיבו|תגיבי|הגיבו|כתבו|תכתבו)\s+[\"'“”״]?([\u0590-\u05ff\w-]{2,24})", re.I)
_SKIP = {"below", "here", "me", "the", "and", "for", "לי", "את", "בתגובות"}


@dataclass
class Post:
    author: str
    url: str
    caption: str
    posted_at: dt.datetime | None
    likes: int
    comments: int
    views: int | None
    route: str                     # official | apify
    score: float = 0.0
    outlier: float = 0.0

    @property
    def comment_word(self):
        for m in _WORD.finditer(self.caption or ""):
            word = (m.group(1) or m.group(2) or "").strip()
            if word and word.lower() not in _SKIP:
                return word
        return None


def engagement(likes, comments, views):
    """Likes + 2 x comments, plus a small share of views when the number exists."""
    return float(likes + 2 * comments + (views or 0) / 50)


def _int(v):
    try:
        return max(0, int(v))
    except (TypeError, ValueError):
        return 0


def _time(v):
    if not v:
        return None
    try:
        t = dt.datetime.fromisoformat(str(v).replace("Z", "+00:00").replace("+0000", "+00:00"))
        return t if t.tzinfo else t.replace(tzinfo=dt.timezone.utc)
    except ValueError:
        return None


def from_meta(item, author):
    likes, comments = _int(item.get("like_count")), _int(item.get("comments_count"))
    views = item.get("view_count")
    p = Post(author, item.get("permalink", ""), item.get("caption") or "", _time(item.get("timestamp")),
             likes, comments, _int(views) if views is not None else None, "official")
    p.score = engagement(likes, comments, p.views)
    return p


def from_apify(item):
    author = item.get("ownerUsername")
    if item.get("error") or not author:           # error rows and hashtag summary rows are not posts
        return None
    likes = _int(item.get("likesCount"))           # Apify returns -1 when likes are hidden
    comments = _int(item.get("commentsCount"))
    views = item.get("videoPlayCount") or item.get("videoViewCount")
    code = item.get("shortCode")
    p = Post(author, item.get("url") or (f"https://www.instagram.com/p/{code}/" if code else ""),
             item.get("caption") or "", _time(item.get("timestamp")), likes, comments,
             _int(views) if views else None, "apify")
    p.score = engagement(likes, comments, p.views)
    return p
