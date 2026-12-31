"""The unofficial route: Apify actors that read public Instagram pages. Costs money per result."""
import logging

import requests

from .posts import from_apify

log = logging.getLogger("happppify.apify")
API = "https://api.apify.com/v2"
ACCOUNTS_ACTOR = "apify~instagram-scraper"
HASHTAGS_ACTOR = "apify~instagram-hashtag-scraper"
TIMEOUT = 290          # the synchronous endpoint stops after 300 seconds


def estimate_usd(results, price_per_result):
    return round(results * price_per_result, 4)


def _run(token, actor, payload, max_items, max_usd):
    r = requests.post(f"{API}/acts/{actor}/run-sync-get-dataset-items",
                      headers={"Authorization": f"Bearer {token}"},
                      params={"maxItems": max_items, "maxTotalChargeUsd": max_usd, "clean": "true"}, json=payload, timeout=TIMEOUT)
    if r.status_code >= 400:
        raise RuntimeError(f"Apify answered HTTP {r.status_code}: {r.text[:160]}")
    rows = r.json()
    return rows if isinstance(rows, list) else []


def scan_accounts(token, handles, per_account, since_days, max_usd):
    payload = {"directUrls": [f"https://www.instagram.com/{h}/" for h in handles],
               "resultsType": "posts", "resultsLimit": per_account,
               "onlyPostsNewerThan": f"{max(1, since_days)} days"}
    rows = _run(token, ACCOUNTS_ACTOR, payload, per_account * len(handles), max_usd)
    return [p for p in map(from_apify, rows) if p]


def scan_hashtags(token, tags, per_hashtag, max_usd):
    payload = {"hashtags": tags, "resultsType": "posts", "resultsLimit": per_hashtag}
    rows = _run(token, HASHTAGS_ACTOR, payload, per_hashtag * len(tags), max_usd)
    return [p for p in map(from_apify, rows) if p]
