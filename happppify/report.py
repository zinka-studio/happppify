"""Ranks posts and writes the markdown report."""
import datetime as dt
import statistics


def rank(posts, top_n, since=None):
    """outlier = a post's score divided by the median score of the same author in this run.
    Older posts still count for the median; `since` only hides them from the list."""
    by_author = {}
    for p in posts:
        by_author.setdefault(p.author, []).append(p.score)
    for p in posts:
        median = statistics.median(by_author[p.author]) or 1.0
        p.outlier = round(p.score / median, 2)
    shown = [p for p in posts if not since or not p.posted_at or p.posted_at >= since]
    return sorted(shown, key=lambda p: (p.outlier, p.score), reverse=True)[:top_n]


def render(top, notes, date=None):
    date = date or dt.date.today().isoformat()
    lines = [f"# HAPPPPIFY report {date}", "",
             "Outlier = how many times a post beat the median of the same author in this run.", ""]
    for i, p in enumerate(top, 1):
        views = f" | views {p.views}" if p.views is not None else ""
        word = f" | comment word: {p.comment_word}" if p.comment_word else ""
        text = " ".join((p.caption or "").split())[:140]
        lines += [f"{i}. @{p.author} | outlier {p.outlier} | likes {p.likes} | comments {p.comments}{views}{word}",
                  f"   {text}", f"   {p.url}", ""]
    lines += ["## Run log", ""] + [f"- {n}" for n in notes] + [""]
    return "\n".join(lines)
