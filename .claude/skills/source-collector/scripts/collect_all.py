"""
전체 소스 수집 진입점 (STEP 1).
모든 수집기를 실행하고 step1_raw.json을 생성한다.
"""

import json
import sys
from datetime import datetime, timezone
from pathlib import Path

import arxiv_collector
import semantic_scholar_collector
import twitter_collector
import youtube_collector
import github_collector
import news_collector
import linkedin_collector


def is_excluded(item: dict, exclusion_keywords: list[str]) -> bool:
    text = f"{item.get('title', '')} {item.get('abstract', '')}".lower()
    return any(kw.lower() in text for kw in exclusion_keywords)


def validate_item(item: dict) -> bool:
    required = ["id", "category", "title", "url", "source", "published_at"]
    return all(item.get(f) for f in required)


def main(config_path: str, output_dir: str) -> str:
    config_file = Path(config_path)
    with open(config_file) as f:
        config = json.load(f)

    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)

    exclusion_keywords = config.get("exclusion_keywords", [])
    error_log: list[dict] = []
    all_items: list[dict] = []

    collectors = [
        ("arxiv",             arxiv_collector,            config.get("arxiv", {})),
        ("semantic_scholar",  semantic_scholar_collector, config.get("semantic_scholar", {})),
        ("twitter",           twitter_collector,          config),
        ("youtube",           youtube_collector,          config),
        ("github",            github_collector,           config),
        ("google_news",       news_collector,             config),
        ("linkedin",          linkedin_collector,         config),
    ]

    for source_name, module, cfg in collectors:
        try:
            items = module.run(cfg, output_path)
            valid_items = [i for i in items if validate_item(i)]
            filtered = [i for i in valid_items if not is_excluded(i, exclusion_keywords)]
            all_items.extend(filtered)
            print(f"[collect_all] {source_name}: {len(filtered)} valid items (excluded: {len(valid_items) - len(filtered)})")
        except Exception as e:
            error_log.append({"source": source_name, "error": str(e)})
            print(f"[collect_all] SKIP {source_name}: {e}")

    if error_log:
        error_path = output_path / "step1_errors.json"
        with open(error_path, "w", encoding="utf-8") as f:
            json.dump(error_log, f, ensure_ascii=False, indent=2)

    # 카테고리별 분포 확인
    by_cat = {}
    for item in all_items:
        cat = item.get("category", "?")
        by_cat[cat] = by_cat.get(cat, 0) + 1
    print(f"[collect_all] Distribution: {by_cat}")

    if not all_items:
        raise RuntimeError("No items collected from any source — aborting pipeline")

    output_file = output_path / "step1_raw.json"
    with open(output_file, "w", encoding="utf-8") as f:
        json.dump(all_items, f, ensure_ascii=False, indent=2)

    print(f"[collect_all] step1_raw.json written: {len(all_items)} items → {output_file}")
    return str(output_file)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: collect_all.py <sources_config.json> <output_dir>")
        sys.exit(1)
    result = main(sys.argv[1], sys.argv[2])
    print(f"OUTPUT: {result}")
