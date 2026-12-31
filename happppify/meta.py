"""The official route: Meta Graph API (free). Reads other professional accounts and hashtags."""
import logging

import requests

from .posts import from_meta

log = logging.getLogger("happppify.meta")
API = "https://graph.facebook.com/v25.0"
BASE = "id,caption,like_count,comments_count,timestamp,media_type,permalink"
TIMEOUT = 60


class MetaError(RuntimeError):
    pass


def _get(session, path, **params):
    r = session.get(f"{API}/{path}", params=params, timeout=TIMEOUT)
    body = r.json() if r.content else {}
    if r.status_code >= 400 or "error" in body:
        raise MetaError((body.get("error") or {}).get("message") or r.text[:200])
    return body


def _session(token):
    s = requests.Session()
    s.headers["Authorization"] = f"Bearer {token}"
    return s


def read_account(session, ig_user_id, handle, limit):
    """Posts of one Business or Creator account. view_count is asked for first and dropped if refused."""
    def query(fields):
        return _get(session, ig_user_id, fields=f"business_discovery.username({handle})"
                    f"{{username,media.limit({limit}){{{fields}}}}}")["business_discovery"]
    try:
        data = query(BASE + ",media_product_type,view_count")
    except MetaError:
        data = query(BASE)
    return [from_meta(m, data.get("username") or handle) for m in (data.get("media") or {}).get("data", [])]


def read_hashtag(session, ig_user_id, tag, limit):
    """Top media of a hashtag. Meta does not return the author, so posts are labelled with the tag."""
    hid = _get(session, "ig_hashtag_search", user_id=ig_user_id, q=tag)["data"][0]["id"]
    media = _get(session, f"{hid}/top_media", user_id=ig_user_id, limit=limit, fields=BASE)["data"]
    return [from_meta(m, f"#{tag}") for m in media]


def scan(token, ig_user_id, accounts, hashtags, per_account, per_hashtag):
    """Returns (posts, unreadable_accounts, notes). One failure never stops the rest."""
    s, posts, unreadable, notes = _session(token), [], [], []
    for h in accounts:
        try:
            posts += read_account(s, ig_user_id, h, per_account)
        except Exception as exc:
            if not unreadable:
                notes.append(f"first official API error (@{h}): {exc}")
            unreadable.append(h)
            log.warning("official API could not read %s: %s", h, exc)
    for t in hashtags:
        try:
            posts += read_hashtag(s, ig_user_id, t, per_hashtag)
        except Exception as exc:
            notes.append(f"hashtag #{t}: {exc}")
    return posts, unreadable, notes
