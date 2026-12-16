"""Public US storefronts only. Never fetch a URL supplied by a user."""
from datetime import datetime
import re
import time
from urllib.parse import urlsplit, parse_qs
from fastapi import HTTPException
import requests
from google_play_scraper import app, reviews, Sort

PLAY = "Google Play"
APPLE = "App Store"


def normalize(platform, value):
    value = value.strip()
    if platform not in (PLAY, APPLE):
        raise HTTPException(422, "Unsupported store")
    if "://" in value:
        try:
            url = urlsplit(value)
            if url.scheme != "https":
                raise ValueError
            if platform == PLAY and url.netloc == "play.google.com" and url.path.rstrip("/") == "/store/apps/details":
                value = parse_qs(url.query)["id"][0]
            elif platform == APPLE and url.netloc == "apps.apple.com" and "/app/" in url.path:
                value = url.path.rstrip("/").split("/")[-1].removeprefix("id")
            else:
                raise ValueError
        except (ValueError, KeyError, IndexError):
            raise HTTPException(422, "Paste a valid HTTPS link for the selected store")
    pattern = r"[A-Za-z][\w]*(?:\.[A-Za-z][\w]*)+" if platform == PLAY else r"[1-9][0-9]{1,17}"
    if len(value)>200 or not re.fullmatch(pattern, value, re.ASCII):
        raise HTTPException(422, "Invalid application ID for this store")
    return value


def retry(fn):
    for delay in (1, 2, 0):
        try:
            return fn()
        except HTTPException:
            raise
        except Exception as e:
            if type(e).__name__ == "NotFoundError":
                raise HTTPException(404,"Application not found in US store")
            if not delay:
                raise HTTPException(502,"Store unavailable or response invalid. Retry later.") from e
            time.sleep(delay)


def apple(path, **params):
    response = requests.get("https://itunes.apple.com/"+path, params=params, timeout=(4,12))
    if response.status_code == 404:
        raise HTTPException(404, "App or review feed unavailable in US store")
    response.raise_for_status()
    return response.json()


def validate(platform, value):
    key = normalize(platform, value)
    if platform == PLAY:
        info = retry(lambda: app(key,lang="en",country="us"))
        if not info or info.get("appId") != key:
            raise HTTPException(404, "Application not found")
    else:
        found = retry(lambda: apple("lookup",id=key,country="us")["results"])
        if not any(str(row.get("trackId")) == key and row.get("wrapperType") == "software" for row in found):
            raise HTTPException(404,"App not available on US App Store")
    return key


def collect(platform, value, limit=500):
    key = normalize(platform, value)
    limit = min(500,max(1,limit))
    rows = {}
    if platform == PLAY:
        for order in (Sort.NEWEST, Sort.MOST_RELEVANT):
            batch = retry(lambda: reviews(key,lang="en",country="us",sort=order,count=(limit+1)//2)[0])
            for item in batch:
                if item.get("reviewId") and item.get("content"):
                    rows[str(item["reviewId"])] = item
    else:
        for page in range(1,11):
            feed = retry(lambda: apple(f"us/rss/customerreviews/page={page}/id={key}/sortby=mostrecent/json")["feed"])
            entries = feed.get("entry",[])
            before = len(rows)
            for item in entries:
                if "im:rating" not in item:
                    continue
                rid = item["id"]["label"]
                rows[rid] = dict(reviewId=rid,content=item["content"]["label"],
                    at=datetime.fromisoformat(item["updated"]["label"].replace("Z","+00:00")),
                    score=int(item["im:rating"]["label"]),
                    reviewCreatedVersion=item.get("im:version",{}).get("label"))
            if len(rows)>=limit or len(rows)==before or not any(l.get("rel")=="next" for l in feed.get("link",[])):
                break
    return list(rows.values())[:limit]
