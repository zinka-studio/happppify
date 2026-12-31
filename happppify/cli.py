"""python -m happppify [--dry-run] [--limit N] [--sources FILE]"""
import argparse
import datetime as dt
import json
import logging
import os
import sys
from pathlib import Path

from . import apify, config, export, meta, report, posts as posts_mod


def collect(src, args):
    """Official first. Accounts it cannot read go to Apify only when the source setting allows it."""
    s, have = src.settings, config.keys()
    mode = s.source.lower()
    cap = (lambda n: min(n, args.limit)) if args.limit else (lambda n: n)
    per_acc, per_tag = cap(s.per_account), cap(s.per_hashtag)
    notes, out = [], []

    if args.dry_run:
        sample = json.loads((config.ROOT / "tests" / "sample.json").read_text(encoding="utf-8"))
        out = [posts_mod.from_apify(r) for r in sample]
        return [p for p in out if p], ["dry run: posts read from tests/sample.json, nothing was called"]

    use_meta = have["meta"] and mode in ("auto", "official")
    use_apify = have["apify"] and mode in ("auto", "apify")
    if mode == "official" and not have["meta"]:
        raise SystemExit("source: official needs META_GRAPH_TOKEN and META_IG_USER_ID in .env. See docs/INSTALL.md, section 7")
    if mode == "apify" and not have["apify"]:
        raise SystemExit("source: apify needs APIFY_API_TOKEN in .env")
    if not (use_meta or use_apify):
        raise SystemExit("No usable keys in .env. See docs/INSTALL.md, sections 7 and 8.")

    spent, budget = 0.0, s.budget_usd or float("inf")
    todo_accounts, todo_tags = list(src.accounts), list(src.hashtags)

    if use_meta:
        found, unreadable, meta_notes = meta.scan(os.environ["META_GRAPH_TOKEN"], os.environ["META_IG_USER_ID"],
                                                  todo_accounts, todo_tags, per_acc, per_tag)
        out += found
        notes.append(f"official API: {len(found)} posts, cost $0")
        notes += meta_notes
        todo_accounts = unreadable
        todo_tags = [t for t in todo_tags if any(f"hashtag #{t}:" in n for n in meta_notes)]
        if todo_accounts and not use_apify:
            notes.append("not readable through the official API: " + ", ".join(todo_accounts))
    if use_apify and (todo_accounts or todo_tags):
        for label, items, per, call in (("accounts", todo_accounts, per_acc, lambda usd: apify.scan_accounts(
                os.environ["APIFY_API_TOKEN"], todo_accounts, per_acc, s.since_days, usd)),
                ("hashtags", todo_tags, per_tag, lambda usd: apify.scan_hashtags(
                    os.environ["APIFY_API_TOKEN"], todo_tags, per_tag, usd))):
            if not items:
                continue
            cost = apify.estimate_usd(per * len(items), s.price_per_result)
            if spent + cost > budget:
                notes.append(f"Apify {label}: skipped, estimated ${cost:.3f} passes the budget of ${s.budget_usd:.2f}")
                continue
            try:
                got = call(max(cost, 0.01))
            except Exception as exc:
                notes.append(f"Apify {label}: failed ({exc})")
                continue
            spent += cost
            out += got
            notes.append(f"Apify {label}: {len(got)} posts, estimated cost ${cost:.3f}")
    if spent:
        notes.append(f"estimated total cost: ${spent:.3f} (check the real number in the Apify console)")
    else:
        notes.append("total cost: $0, no Apify run completed")
    return out, notes


def main(argv=None):
    ap = argparse.ArgumentParser(prog="happppify", description="Instagram competitor scan")
    ap.add_argument("--dry-run", action="store_true", help="use tests/sample.json, no keys needed")
    ap.add_argument("--limit", type=int, help="cap posts per account and per hashtag (cheap test)")
    ap.add_argument("--sources", default=str(config.ROOT / "sources.txt"))
    args = ap.parse_args(argv)
    logging.basicConfig(level=logging.WARNING, format="%(levelname)s %(message)s")
    config.load_env()
    path = Path(args.sources)
    if not path.is_file():
        path = config.ROOT / "sources.example.txt"
        print(f"sources.txt not found, using {path.name}", file=sys.stderr)
    src = config.load_sources(path)
    found, notes = collect(src, args)
    since = None if args.dry_run else dt.datetime.now(dt.timezone.utc) - dt.timedelta(days=src.settings.since_days)
    top = report.rank(found, src.settings.top_n, since)
    out_dir = config.ROOT / "reports"
    out_dir.mkdir(exist_ok=True)
    target = out_dir / f"{dt.date.today().isoformat()}.md"
    target.write_text(report.render(top, notes), encoding="utf-8")
    export.write(found, out_dir / dt.date.today().isoformat())
    print(f"{len(found)} posts, report: {target} (all the data: .csv and .json next to it)")
    return 0
