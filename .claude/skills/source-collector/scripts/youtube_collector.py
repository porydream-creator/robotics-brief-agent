"""
YouTube 채널 수집기.
등록된 채널의 최신 업데이트 영상을 수집한다.
"""

import json
import os
import time
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta
from pathlib import Path


YT_API = "https://www.googleapis.com/youtube/v3"


def fetch_channel_videos(channel_id: str, channel_name: str, api_key: str, max_results: int, days_back: int) -> list[dict]:
    published_after = (datetime.now(timezone.utc) - timedelta(days=days_back)).strftime("%Y-%m-%dT%H:%M:%SZ")
    params = urllib.parse.urlencode({
        "part": "snippet",
        "channelId": channel_id,
        "maxResults": max_results,
        "order": "date",
        "publishedAfter": published_after,
        "type": "video",
        "key": api_key,
    })
    url = f"{YT_API}/search?{params}"
    req = urllib.request.Request(url)
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            data = json.loads(resp.read())
    except Exception as e:
        print(f"[youtube] Fetch failed for {channel_name}: {e}")
        return []

    items = []
    for item in data.get("items", []):
        video_id = item.get("id", {}).get("videoId", "")
        if not video_id:
            continue
        snippet = item.get("snippet", {})
        title = snippet.get("title", "")
        description = (snippet.get("description") or "")[:500]
        published_at = snippet.get("publishedAt", datetime.now(timezone.utc).isoformat())
        view_count = 0

        items.append({
            "id": f"youtube_{video_id}",
            "category": "S",
            "title": title,
            "abstract": description,
            "authors": [channel_name],
            "url": f"https://www.youtube.com/watch?v={video_id}",
            "source": "youtube",
            "source_priority": 4,
            "published_at": published_at,
            "raw_metrics": {
                "view_count": view_count,
                "channel_name": channel_name,
                "social_mentions": 0,
                "github_stars": 0,
            },
        })
    return items


def run(config: dict, output_path: Path) -> list[dict]:
    api_key = os.environ.get("YOUTUBE_DATA_API_KEY", "")
    if not api_key:
        print("[youtube] YOUTUBE_DATA_API_KEY not set — skipping")
        return []

    channels = config.get("youtube_channels", [])
    max_results = config.get("youtube_max_results", 5)
    all_items = []

    for ch in channels:
        ch_id = ch.get("id", "")
        ch_name = ch.get("name", ch_id)
        try:
            items = fetch_channel_videos(ch_id, ch_name, api_key, max_results, days_back=3)
            all_items.extend(items)
            print(f"[youtube] {ch_name}: {len(items)} videos")
            time.sleep(0.5)
        except Exception as e:
            print(f"[youtube] ERROR {ch_name}: {e}")

    print(f"[youtube] Total {len(all_items)} videos collected")
    return all_items


if __name__ == "__main__":
    import sys
    config_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("sources_config.json")
    with open(config_path) as f:
        cfg = json.load(f)
    results = run(cfg, Path("."))
    print(json.dumps(results[:2], indent=2, ensure_ascii=False))
