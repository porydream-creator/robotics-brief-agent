"""
중복 제거 (STEP 3).
arXiv ID 매칭 및 제목 유사도(0.85 이상)로 중복을 탐지한다.
원천 소스 우선순위에 따라 대표 항목을 선택한다.
"""

import json
import re
import sys
from difflib import SequenceMatcher
from pathlib import Path


# 원천 소스 우선순위 (낮을수록 높은 우선순위)
SOURCE_PRIORITY = {
    "arxiv": 1,
    "semantic_scholar": 1,
    "github": 3,
    "google_news": 4,
    "youtube": 4,
    "twitter": 5,
    "linkedin_via_news": 4,
}

TITLE_SIMILARITY_THRESHOLD = 0.85


def normalize_title(title: str) -> str:
    title = title.lower()
    title = re.sub(r"\[github\]\s*", "", title)
    title = re.sub(r"[^\w\s]", " ", title)
    title = re.sub(r"\s+", " ", title).strip()
    return title


def title_similarity(a: str, b: str) -> float:
    return SequenceMatcher(None, normalize_title(a), normalize_title(b)).ratio()


def extract_arxiv_id(item: dict) -> str | None:
    raw_metrics = item.get("raw_metrics", {})
    arxiv_id = raw_metrics.get("arxiv_id")
    if arxiv_id:
        return arxiv_id
    url = item.get("url", "")
    if "arxiv.org/abs/" in url:
        return url.split("/abs/")[-1].split("v")[0]
    return None


def get_priority(item: dict) -> int:
    return SOURCE_PRIORITY.get(item.get("source", ""), 99)


def merge_duplicates(items: list[dict]) -> list[dict]:
    """중복 그룹을 탐지하고 최우선 소스 항목만 남긴다."""
    groups: list[list[int]] = []
    assigned = set()

    arxiv_id_map: dict[str, int] = {}
    for i, item in enumerate(items):
        aid = extract_arxiv_id(item)
        if aid:
            if aid in arxiv_id_map:
                existing = arxiv_id_map[aid]
                # 같은 그룹에 추가
                for g in groups:
                    if existing in g:
                        g.append(i)
                        assigned.add(i)
                        break
            else:
                arxiv_id_map[aid] = i

    for i, item_i in enumerate(items):
        if i in assigned:
            continue
        group = [i]
        for j, item_j in enumerate(items):
            if j <= i or j in assigned:
                continue
            if item_i.get("category") != item_j.get("category"):
                continue
            sim = title_similarity(item_i.get("title", ""), item_j.get("title", ""))
            if sim >= TITLE_SIMILARITY_THRESHOLD:
                group.append(j)
                assigned.add(j)
        groups.append(group)

    deduped = []
    for group in groups:
        group_items = [items[idx] for idx in group]
        # 우선순위가 가장 높은(숫자 낮은) 항목 선택
        best = min(group_items, key=get_priority)
        duplicate_sources = [
            {"source": it.get("source"), "url": it.get("url")}
            for it in group_items if it is not best
        ]
        result = {
            **best,
            "canonical_url": best.get("url"),
            "duplicate_sources": duplicate_sources,
        }
        deduped.append(result)

    return deduped


def main(input_path: str, output_path: str) -> str:
    with open(input_path, encoding="utf-8") as f:
        items = json.load(f)

    print(f"[dedup] Input: {len(items)} items")
    deduped = merge_duplicates(items)
    removed = len(items) - len(deduped)
    print(f"[dedup] Removed {removed} duplicates → {len(deduped)} unique items")

    out_file = Path(output_path)
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(deduped, f, ensure_ascii=False, indent=2)

    print(f"[dedup] step3_deduped.json written → {out_file}")
    return str(out_file)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: dedup.py <step2_filtered.json> <step3_deduped.json>")
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])
