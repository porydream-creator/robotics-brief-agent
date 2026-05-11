"""
arXiv 논문 수집기.
cs.RO, cs.AI, cs.LG 카테고리에서 최근 24시간 이내 제출된 논문을 수집한다.
"""

import json
import time
import urllib.request
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timezone, timedelta
from pathlib import Path


ARXIV_API = "http://export.arxiv.org/api/query"
NS = {"atom": "http://www.w3.org/2005/Atom", "arxiv": "http://arxiv.org/schemas/atom"}


def fetch_arxiv(category: str, max_results: int, days_back: int) -> list[dict]:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days_back)
    query = f"cat:{category}"
    params = urllib.parse.urlencode({
        "search_query": query,
        "start": 0,
        "max_results": max_results,
        "sortBy": "submittedDate",
        "sortOrder": "descending",
    })
    url = f"{ARXIV_API}?{params}"

    for attempt in range(3):
        try:
            with urllib.request.urlopen(url, timeout=30) as resp:
                xml_data = resp.read()
            break
        except Exception as e:
            if attempt == 2:
                raise RuntimeError(f"arXiv fetch failed for {category}: {e}") from e
            time.sleep(5 * (attempt + 1))

    root = ET.fromstring(xml_data)
    items = []

    for entry in root.findall("atom:entry", NS):
        published_str = entry.findtext("atom:published", default="", namespaces=NS)
        if not published_str:
            continue

        published_at = datetime.fromisoformat(published_str.replace("Z", "+00:00"))
        if published_at < cutoff:
            continue

        arxiv_id_raw = entry.findtext("atom:id", default="", namespaces=NS)
        arxiv_id = arxiv_id_raw.split("/abs/")[-1] if "/abs/" in arxiv_id_raw else arxiv_id_raw

        title = (entry.findtext("atom:title", default="", namespaces=NS) or "").strip().replace("\n", " ")
        abstract = (entry.findtext("atom:summary", default="", namespaces=NS) or "").strip().replace("\n", " ")

        authors = [
            a.findtext("atom:name", default="", namespaces=NS)
            for a in entry.findall("atom:author", NS)
        ]

        canonical_url = f"https://arxiv.org/abs/{arxiv_id}"

        items.append({
            "id": f"arxiv_{arxiv_id.replace('/', '_')}",
            "category": "P",
            "title": title,
            "abstract": abstract,
            "authors": authors,
            "url": canonical_url,
            "source": "arxiv",
            "source_priority": 1,
            "published_at": published_at.isoformat(),
            "raw_metrics": {
                "arxiv_id": arxiv_id,
                "social_mentions": 0,
                "github_stars": 0,
            },
        })

    return items


def run(config: dict, output_path: Path) -> list[dict]:
    categories = config.get("categories", ["cs.RO", "cs.AI", "cs.LG"])
    max_results = config.get("max_results", 50)
    days_back = config.get("days_back", 1)

    all_items: list[dict] = []
    seen_ids: set[str] = set()

    for cat in categories:
        try:
            items = fetch_arxiv(cat, max_results, days_back)
            for item in items:
                if item["id"] not in seen_ids:
                    seen_ids.add(item["id"])
                    all_items.append(item)
            print(f"[arxiv] {cat}: {len(items)} papers collected")
            time.sleep(3)
        except Exception as e:
            print(f"[arxiv] ERROR {cat}: {e}")

    return all_items


if __name__ == "__main__":
    import sys
    config_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("sources_config.json")
    with open(config_path) as f:
        cfg = json.load(f)
    results = run(cfg.get("arxiv", {}), Path("."))
    print(json.dumps(results[:2], indent=2, ensure_ascii=False))
