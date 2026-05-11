"""
GitHub 레포지토리 수집기.
로보틱스 관련 키워드로 스타 증가율 상위 레포를 수집한다.
"""

import json
import os
import time
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta
from pathlib import Path


GITHUB_API = "https://api.github.com/search/repositories"


def fetch_github_repos(query: str, min_stars: int, max_results: int, days_back: int, token: str) -> list[dict]:
    cutoff = (datetime.now(timezone.utc) - timedelta(days=days_back)).strftime("%Y-%m-%d")
    full_query = f"{query} stars:>{min_stars} pushed:>{cutoff}"
    params = urllib.parse.urlencode({
        "q": full_query,
        "sort": "stars",
        "order": "desc",
        "per_page": min(max_results, 30),
    })
    url = f"{GITHUB_API}?{params}"
    headers = {
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    if token:
        headers["Authorization"] = f"Bearer {token}"

    for attempt in range(3):
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read())
        except Exception as e:
            if attempt == 2:
                raise RuntimeError(f"GitHub fetch failed: {e}") from e
            time.sleep(5 * (attempt + 1))
    return {}


def run(config: dict, output_path: Path) -> list[dict]:
    token = os.environ.get("GITHUB_TOKEN", "")
    gh_cfg = config.get("github", {})
    query = gh_cfg.get("query", "robotics humanoid manipulation embodied-ai")
    min_stars = gh_cfg.get("min_stars", 50)
    max_results = gh_cfg.get("max_results", 20)
    days_back = gh_cfg.get("days_back", 7)

    try:
        data = fetch_github_repos(query, min_stars, max_results, days_back, token)
    except Exception as e:
        print(f"[github] ERROR: {e}")
        return []

    items = []
    for repo in data.get("items", []):
        repo_id = repo.get("id", "")
        name = repo.get("full_name", "")
        description = (repo.get("description") or "")[:300]
        stars = repo.get("stargazers_count", 0)
        url = repo.get("html_url", "")
        pushed_at = repo.get("pushed_at", datetime.now(timezone.utc).isoformat())
        topics = repo.get("topics", [])
        owner_type = repo.get("owner", {}).get("type", "")

        items.append({
            "id": f"github_{repo_id}",
            "category": "S",
            "title": f"[GitHub] {name}: {description[:80]}",
            "abstract": f"{description} Topics: {', '.join(topics)}",
            "authors": [name.split("/")[0]],
            "url": url,
            "source": "github",
            "source_priority": 3,
            "published_at": pushed_at,
            "raw_metrics": {
                "stars": stars,
                "topics": topics,
                "owner_type": owner_type,
                "social_mentions": 0,
                "github_stars": stars,
            },
        })

    print(f"[github] {len(items)} repos collected")
    return items


if __name__ == "__main__":
    import sys
    config_path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("sources_config.json")
    with open(config_path) as f:
        cfg = json.load(f)
    results = run(cfg, Path("."))
    print(json.dumps(results[:2], indent=2, ensure_ascii=False))
