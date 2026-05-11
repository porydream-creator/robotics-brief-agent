"""
X/Twitter 수집기 (Free 티어).
사전 등록된 계정의 타임라인을 수집한다. 키워드 검색은 하지 않는다.
"""

import json
import os
import time
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta
from pathlib import Path


TWITTER_API = "https://api.twitter.com/2"


def get_user_id(username: str, bearer_token: str) -> str | None:
    url = f"{TWITTER_API}/users/by/username/{username}?user.fields=id,name,public_metrics"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {bearer_token}"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = json.loads(resp.read())
        return data.get("data", {}).get("id")
    except Exception as e:
        print(f"[twitter] Cannot resolve @{username}: {e}")
        return None


def fetch_user_timeline(user_id: str, bearer_token: str, since_hours: int = 24) -> list[dict]:
    start_time = (datetime.now(timezone.utc) - timedelta(hours=since_hours)).strftime("%Y-%m-%dT%H:%M:%SZ")
    params = urllib.parse.urlencode({
        "max_results": 10,
        "start_time": start_time,
        "tweet.fields": "created_at,public_metrics,entities",
        "expansions": "author_id",
        "user.fields": "name,username,public_metrics",
    })
    url = f"{TWITTER_API}/users/{user_id}/tweets?{params}"
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {bearer_token}"})
    try:
        with urllib.request.urlopen(req, timeout=15) as resp:
            return json.loads(resp.read())
    except Exception as e:
        print(f"[twitter] Timeline fetch failed for user_id={user_id}: {e}")
        return {}


def run(config: dict, output_path: Path) -> list[dict]:
    bearer_token = os.environ.get("TWITTER_BEARER_TOKEN", "")
    if not bearer_token:
        print("[twitter] TWITTER_BEARER_TOKEN not set — skipping")
        return []

    accounts = config.get("twitter_accounts", [])
    items = []

    for username in accounts:
        try:
            user_id = get_user_id(username, bearer_token)
            if not user_id:
                continue

            resp = fetch_user_timeline(user_id, bearer_token)
            tweets = resp.get("data") or []
            users_map = {
                u["id"]: u
                for u in (resp.get("includes") or {}).get("users", [])
            }

            for tweet in tweets:
                tweet_id = tweet.get("id", "")
                text = tweet.get("text", "")
                created_at = tweet.get("created_at", datetime.now(timezone.utc).isoformat())
                metrics = tweet.get("public_metrics", {})
                author_id = tweet.get("author_id", "")
                author = users_map.get(author_id, {})
                author_username = author.get("username", username)
                follower_count = author.get("public_metrics", {}).get("followers_count", 0)

                items.append({
                    "id": f"twitter_{tweet_id}",
                    "category": "N",
                    "title": text[:120] + ("…" if len(text) > 120 else ""),
                    "abstract": text,
                    "authors": [f"@{author_username}"],
                    "url": f"https://twitter.com/{author_username}/status/{tweet_id}",
                    "source": "twitter",
                    "source_priority": 5,
                    "published_at": created_at,
                    "raw_metrics": {
                        "likes": metrics.get("like_count", 0),
                        "retweets": metrics.get("retweet_count", 0),
                        "replies": metrics.get("reply_count", 0),
                        "follower_count": follower_count,
                        "social_mentions": metrics.get("like_count", 0) + metrics.get("retweet_count", 0),
                        "github_stars": 0,
                    },
                })

            time.sleep(1)
        except Exception as e:
            print(f"[twitter] ERROR @{username}: {e}")

    print(f"[twitter] {len(items)} tweets collected from {len(accounts)} accounts")
    return items


if __name__ == "__main__":
    import sys
    config_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("sources_config.json")
    with open(config_path) as f:
        cfg = json.load(f)
    results = run(cfg, Path("."))
    print(json.dumps(results[:2], indent=2, ensure_ascii=False))
