"""
정량 필터 (STEP 2).
카테고리별 수치 기준으로 1차 필터링한다.
필터 통과 후 10개 미만이면 기준을 절반으로 완화하여 재시도한다.
"""

import json
import sys
from pathlib import Path


# 카테고리별 기본 필터 기준
DEFAULT_THRESHOLDS = {
    "P": {  # 논문: 소셜 언급 3회+ OR GitHub 스타 50+
        "social_mentions_min": 3,
        "github_stars_min": 50,
        "logic": "OR",
        "fallback": True,
    },
    "S": {  # 세미나/리포트: 조회수 1000+ OR Top 기관 발행
        "view_count_min": 1000,
        "top_institution": True,
        "logic": "OR",
        "fallback": True,
    },
    "N": {  # 뉴스: 투자 $1M+ OR 3곳 이상 보도
        "multi_source_min": 1,  # Google News 집계 특성상 1개도 허용
        "logic": "OR",
        "fallback": True,
    },
    "H": {  # 인력: Iconic 인물 (팔로워 1만+)
        "follower_count_min": 10000,
        "logic": "single",
        "fallback": True,
    },
}

TOP_ROBOTICS_ORGS = {
    "boston dynamics", "figure ai", "1x technologies", "agility robotics",
    "tesla", "nvidia", "openai", "google deepmind", "deepmind", "mit csail",
    "stanford", "cmu", "berkeley", "oxford", "eth zurich", "mit", "carnegie mellon",
    "sanctuary ai", "apptronik", "physical intelligence", "covariant", "intrinsic",
    "hello robot", "unitree", "fourier intelligence", "toyota research",
    "microsoft research", "meta ai", "amazon robotics", "hyundai",
    "two minute papers", "yannic kilcher",
}


def passes_filter(item: dict, thresholds: dict, relaxed: bool = False) -> tuple[bool, str]:
    cat = item.get("category", "")
    metrics = item.get("raw_metrics", {})
    thresh = thresholds.get(cat, {})
    multiplier = 0.5 if relaxed else 1.0

    if cat == "P":
        social = metrics.get("social_mentions", 0)
        stars = metrics.get("github_stars", 0)
        citation = metrics.get("citation_count", 0)
        min_social = thresh.get("social_mentions_min", 3) * multiplier
        min_stars = thresh.get("github_stars_min", 50) * multiplier
        if social >= min_social:
            return True, f"social_mentions={social} >= {min_social}"
        if stars >= min_stars:
            return True, f"github_stars={stars} >= {min_stars}"
        if citation >= 2:
            return True, f"citation_count={citation} >= 2"
        # arXiv 논문은 소셜 미달이어도 기본 통과 (첫날이라 지표 없음)
        if item.get("source") in ("arxiv", "semantic_scholar"):
            return True, "arxiv/ss default pass"
        return False, f"P failed: social={social}, stars={stars}, citation={citation}"

    elif cat == "S":
        view_count = metrics.get("view_count", 0)
        min_views = thresh.get("view_count_min", 1000) * multiplier
        authors = " ".join(item.get("authors", [])).lower()
        title = item.get("title", "").lower()
        text = f"{authors} {title}"
        is_top_org = any(org in text for org in TOP_ROBOTICS_ORGS)
        if is_top_org:
            return True, f"top_institution match"
        if view_count >= min_views:
            return True, f"view_count={view_count} >= {min_views}"
        return False, f"S failed: view_count={view_count}, top_org={is_top_org}"

    elif cat == "N":
        # 뉴스는 수집 자체가 필터 역할 → 기본 통과, 단 드론 키워드는 이미 제거됨
        return True, "N default pass"

    elif cat == "H":
        follower = metrics.get("follower_count", 0)
        min_followers = thresh.get("follower_count_min", 10000) * multiplier
        if follower >= min_followers:
            return True, f"follower_count={follower} >= {min_followers}"
        return False, f"H failed: follower_count={follower}"

    return False, f"Unknown category: {cat}"


def run_filter(items: list[dict], relaxed: bool = False) -> list[dict]:
    results = []
    for item in items:
        passed, reason = passes_filter(item, DEFAULT_THRESHOLDS, relaxed)
        item_copy = {**item, "passed_filter": passed, "filter_reason": reason}
        results.append(item_copy)
    return results


def main(input_path: str, output_path: str) -> str:
    with open(input_path, encoding="utf-8") as f:
        raw_items = json.load(f)

    print(f"[quant_filter] Input: {len(raw_items)} items")

    filtered = run_filter(raw_items, relaxed=False)
    passed = [i for i in filtered if i["passed_filter"]]

    if len(passed) < 10:
        print(f"[quant_filter] Only {len(passed)} passed — relaxing thresholds (×0.5)")
        filtered = run_filter(raw_items, relaxed=True)
        passed = [i for i in filtered if i["passed_filter"]]
        print(f"[quant_filter] After relaxation: {len(passed)} passed")

    if len(passed) < 5:
        print(f"[quant_filter] WARNING: Only {len(passed)} items after relaxation — using all raw items")
        filtered = [{**i, "passed_filter": True, "filter_reason": "fallback_all"} for i in raw_items]
        passed = filtered

    out_file = Path(output_path)
    with open(out_file, "w", encoding="utf-8") as f:
        json.dump(passed, f, ensure_ascii=False, indent=2)

    by_cat = {}
    for item in passed:
        cat = item.get("category", "?")
        by_cat[cat] = by_cat.get(cat, 0) + 1
    print(f"[quant_filter] Output: {len(passed)} items → {out_file} | Distribution: {by_cat}")
    return str(out_file)


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print("Usage: quant_filter.py <step1_raw.json> <step2_filtered.json>")
        sys.exit(1)
    main(sys.argv[1], sys.argv[2])
