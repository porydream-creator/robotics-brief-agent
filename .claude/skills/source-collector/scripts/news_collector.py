"""
Google News RSS 수집기.
키워드별 Google News RSS 피드에서 최신 뉴스를 수집한다.
"""

import json
import time
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path


GNEWS_RSS = "https://news.google.com/rss/search"


def fetch_google_news(keyword: str, max_results: int) -> list[dict]:
    params = urllib.parse.urlencode({
        "q": keyword,
        "hl": "en-US",
        "gl": "US",
        "ceid": "US:en",
    })
    url = f"{GNEWS_RSS}?{params}"
    headers = {"User-Agent": "Mozilla/5.0 (compatible; RoboticsBriefBot/1.0)"}
    req = urllib.request.Request(url, headers=headers)

    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            xml_data = resp.read()
    except Exception as e:
        print(f"[news] Fetch failed for '{keyword}': {e}")
        return []

    try:
        root = ET.fromstring(xml_data)
    except ET.ParseError as e:
        print(f"[news] XML parse error for '{keyword}': {e}")
        return []

    channel = root.find("channel")
    if channel is None:
        return []

    items = []
    cutoff = datetime.now(timezone.utc) - timedelta(hours=24)

    for i, item in enumerate(channel.findall("item")):
        if i >= max_results:
            break

        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub_date_str = (item.findtext("pubDate") or "").strip()
        description = (item.findtext("description") or "").strip()

        try:
            published_at = parsedate_to_datetime(pub_date_str).astimezone(timezone.utc)
        except Exception:
            published_at = datetime.now(timezone.utc)

        if published_at < cutoff:
            continue

        source_tag = item.find("source")
        source_name = source_tag.text if source_tag is not None else "Google News"

        # 중복 방지를 위한 ID: title 기반 해시
        import hashlib
        item_id = hashlib.md5(title.encode()).hexdigest()[:12]

        items.append({
            "id": f"news_{item_id}",
            "category": "N",
            "title": title,
            "abstract": description[:300],
            "authors": [source_name],
            "url": link,
            "source": "google_news",
            "source_priority": 4,
            "published_at": published_at.isoformat(),
            "raw_metrics": {
                "keyword": keyword,
                "source_name": source_name,
                "social_mentions": 0,
                "github_stars": 0,
            },
        })

    return items


def run(config: dict, output_path: Path) -> list[dict]:
    keywords_cfg = config.get("google_news_keywords", {})
    max_per_kw = config.get("google_news_max_per_keyword", 10)

    all_keywords: list[str] = []
    all_keywords.extend(keywords_cfg.get("en", []))
    all_keywords.extend(keywords_cfg.get("ko", []))

    all_items: list[dict] = []
    seen_ids: set[str] = set()

    for kw in all_keywords:
        try:
            items = fetch_google_news(kw, max_per_kw)
            for item in items:
                if item["id"] not in seen_ids:
                    seen_ids.add(item["id"])
                    all_items.append(item)
            print(f"[news] '{kw}': {len(items)} articles")
            time.sleep(1)
        except Exception as e:
            print(f"[news] ERROR '{kw}': {e}")

    print(f"[news] Total {len(all_items)} articles collected")
    return all_items


if __name__ == "__main__":
    import sys
    config_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("sources_config.json")
    with open(config_path) as f:
        cfg = json.load(f)
    results = run(cfg, Path("."))
    print(json.dumps(results[:2], indent=2, ensure_ascii=False))
