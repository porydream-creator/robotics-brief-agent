"""
Semantic Scholar 논문 수집기.
로보틱스 관련 논문 중 인용수 급증 상위 20건을 수집한다. (arXiv 보완)
"""

import json
import os
import time
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta
from pathlib import Path


SS_SEARCH_URL = "https://api.semanticscholar.org/graph/v1/paper/search"


def fetch_semantic_scholar(query: str, fields: list[str], max_results: int, days_back: int, api_key: str) -> list[dict]:
    cutoff = datetime.now(timezone.utc) - timedelta(days=days_back)
    year_from = cutoff.year

    params = urllib.parse.urlencode({
        "query": query,
        "fields": ",".join(fields),
        "limit": min(max_results, 100),
        "sort": "citationCount",
        "year": f"{year_from}-",
    })
    url = f"{SS_SEARCH_URL}?{params}"

    headers = {"x-api-key": api_key} if api_key else {}

    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = json.loads(resp.read())
            break
        except Exception as e:
            if attempt == 2:
                raise RuntimeError(f"Semantic Scholar fetch failed: {e}") from e
            time.sleep(5 * (attempt + 1))

    items = []
    for paper in data.get("data", []):
        paper_id = paper.get("paperId", "")
        title = paper.get("title", "").strip()
        abstract = paper.get("abstract") or ""
        citation_count = paper.get("citationCount", 0)
        authors = [a.get("name", "") for a in paper.get("authors", [])]
        year = paper.get("year")

        external_ids = paper.get("externalIds") or {}
        arxiv_id = external_ids.get("ArXiv")
        doi = external_ids.get("DOI")

        if arxiv_id:
            url_str = f"https://arxiv.org/abs/{arxiv_id}"
            source_priority = 1
        elif doi:
            url_str = f"https://doi.org/{doi}"
            source_priority = 2
        else:
            url_str = paper.get("url") or f"https://www.semanticscholar.org/paper/{paper_id}"
            source_priority = 3

        items.append({
            "id": f"ss_{paper_id}",
            "category": "P",
            "title": title,
            "abstract": abstract,
            "authors": authors,
            "url": url_str,
            "source": "semantic_scholar",
            "source_priority": source_priority,
            "published_at": f"{year}-01-01T00:00:00+00:00" if year else datetime.now(timezone.utc).isoformat(),
            "raw_metrics": {
                "citation_count": citation_count,
                "arxiv_id": arxiv_id,
                "social_mentions": 0,
                "github_stars": 0,
            },
        })

    return items


def run(config: dict, output_path: Path) -> list[dict]:
    api_key = os.environ.get("SEMANTIC_SCHOLAR_API_KEY", "")
    query = config.get("query", "robotics humanoid manipulation embodied AI")
    fields = config.get("fields", ["title", "abstract", "authors", "year", "citationCount", "externalIds", "url"])
    max_results = config.get("max_results", 20)
    days_back = config.get("days_back", 7)

    try:
        items = fetch_semantic_scholar(query, fields, max_results, days_back, api_key)
        print(f"[semantic_scholar] {len(items)} papers collected")
        return items
    except Exception as e:
        print(f"[semantic_scholar] ERROR: {e}")
        return []


if __name__ == "__main__":
    import sys
    config_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("sources_config.json")
    with open(config_path) as f:
        cfg = json.load(f)
    results = run(cfg.get("semantic_scholar", {}), Path("."))
    print(json.dumps(results[:2], indent=2, ensure_ascii=False))
