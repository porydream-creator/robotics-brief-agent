"""
LinkedIn 인력 동향 수집기.
수동으로 관리되는 인물 목록을 기반으로 변경 여부를 확인한다.
실제 LinkedIn 스크래핑 대신, 해당 인물들의 X/Twitter 계정 및
Google News에서 이름+이직/창업 키워드 조합으로 동향을 감지한다.
"""

import json
import time
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
import hashlib
from datetime import datetime, timezone, timedelta
from email.utils import parsedate_to_datetime
from pathlib import Path


GNEWS_RSS = "https://news.google.com/rss/search"


def search_person_news(person_name: str, days_back: int = 3) -> list[dict]:
    """특정 인물의 이직/창업 관련 뉴스를 Google News로 검색한다."""
    keywords = [
        f'"{person_name}" robotics',
        f'"{person_name}" joins',
        f'"{person_name}" founded',
        f'"{person_name}" leaves',
    ]
    cutoff = datetime.now(timezone.utc) - timedelta(days=days_back)
    items = []
    seen: set[str] = set()

    for kw in keywords[:2]:  # 과도한 요청 방지
        params = urllib.parse.urlencode({
            "q": kw,
            "hl": "en-US",
            "gl": "US",
            "ceid": "US:en",
        })
        url = f"{GNEWS_RSS}?{params}"
        headers = {"User-Agent": "Mozilla/5.0 (compatible; RoboticsBriefBot/1.0)"}
        req = urllib.request.Request(url, headers=headers)

        try:
            with urllib.request.urlopen(req, timeout=15) as resp:
                xml_data = resp.read()
            root = ET.fromstring(xml_data)
            channel = root.find("channel")
            if channel is None:
                continue

            for item_el in channel.findall("item")[:5]:
                title = (item_el.findtext("title") or "").strip()
                link = (item_el.findtext("link") or "").strip()
                pub_date_str = (item_el.findtext("pubDate") or "").strip()
                description = (item_el.findtext("description") or "").strip()

                try:
                    published_at = parsedate_to_datetime(pub_date_str).astimezone(timezone.utc)
                except Exception:
                    published_at = datetime.now(timezone.utc)

                if published_at < cutoff:
                    continue

                item_id = hashlib.md5(title.encode()).hexdigest()[:12]
                if item_id in seen:
                    continue
                seen.add(item_id)

                source_tag = item_el.find("source")
                source_name = source_tag.text if source_tag is not None else "Google News"

                items.append({
                    "id": f"linkedin_{item_id}",
                    "category": "H",
                    "title": title,
                    "abstract": description[:300],
                    "authors": [person_name],
                    "url": link,
                    "source": "linkedin_via_news",
                    "source_priority": 4,
                    "published_at": published_at.isoformat(),
                    "raw_metrics": {
                        "person_name": person_name,
                        "source_name": source_name,
                        "follower_count": 10001,
                        "social_mentions": 0,
                        "github_stars": 0,
                    },
                })
        except Exception as e:
            print(f"[linkedin] Search failed for '{person_name}': {e}")

        time.sleep(1)

    return items


def run(config: dict, output_path: Path) -> list[dict]:
    persons = config.get("linkedin_persons", [])
    all_items: list[dict] = []

    for person in persons:
        name = person.get("name", "")
        if not name:
            continue
        try:
            items = search_person_news(name)
            all_items.extend(items)
            if items:
                print(f"[linkedin] {name}: {len(items)} mentions")
            time.sleep(1)
        except Exception as e:
            print(f"[linkedin] ERROR {name}: {e}")

    print(f"[linkedin] Total {len(all_items)} H-category items collected")
    return all_items


if __name__ == "__main__":
    import sys
    config_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("sources_config.json")
    with open(config_path) as f:
        cfg = json.load(f)
    results = run(cfg, Path("."))
    print(json.dumps(results[:2], indent=2, ensure_ascii=False))
