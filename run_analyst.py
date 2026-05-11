"""
STEP 4~5 진입점 — LLM Ranking & Summarize.
analyst-agent의 AGENT.md에 정의된 로직을 Python 스크립트로 구현한다.
"""

import json
import os
import sys
import time
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

import anthropic


def fetch_url_text(url: str, timeout: int = 15) -> str:
    """URL에서 텍스트를 추출한다."""
    try:
        req = urllib.request.Request(
            url,
            headers={"User-Agent": "Mozilla/5.0 (compatible; RoboticsBriefBot/1.0)"},
        )
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            raw = resp.read()
        # 간단한 HTML 태그 제거
        import re
        text = raw.decode("utf-8", errors="replace")
        text = re.sub(r"<script[^>]*>.*?</script>", " ", text, flags=re.DOTALL)
        text = re.sub(r"<style[^>]*>.*?</style>", " ", text, flags=re.DOTALL)
        text = re.sub(r"<[^>]+>", " ", text)
        text = re.sub(r"\s+", " ", text).strip()
        return text[:3000]
    except Exception as e:
        return ""


def rank_items(items: list[dict], rubric: str, exclusion: str, client: anthropic.Anthropic) -> list[dict]:
    """STEP 4: LLM이 중요도 평가 및 Top 5~10 선정."""
    items_json = json.dumps(items, ensure_ascii=False, indent=1)

    prompt = f"""당신은 로보틱스 산업 전문 분석가입니다. 한국어로 응답하세요.
아래 항목 목록에서 오늘의 로보틱스 브리핑에 포함할 5~10개를 선정하고 중요도 점수를 부여하세요.

## 중요도 루브릭
{rubric[:2000]}

## 제외 목록
{exclusion[:500]}

## 항목 목록
{items_json[:6000]}

## 응답 규칙
- 드론/UAV/무인항공 관련 항목은 절대 선정하지 않는다
- 카테고리 강제 균형 없음 — 오늘의 실제 분포를 반영한다
- 최소 5개, 최대 10개 선정
- 반드시 JSON 배열만 반환 (마크다운 코드블록 없이)

## 응답 형식
각 선정 항목에 아래 필드를 추가하여 반환:
[
  {{
    "id": "기존id",
    "category": "기존카테고리",
    "title": "기존제목",
    "abstract": "기존초록",
    "authors": ["저자"],
    "url": "기존url",
    "source": "기존소스",
    "published_at": "기존날짜",
    "raw_metrics": {{}},
    "canonical_url": "기존url",
    "importance_score": 8,
    "selection_reason": "한국어 선정 이유 1~2문장",
    "rank": 1
  }},
  ...
]"""

    for attempt in range(3):
        try:
            response = client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=4096,
                messages=[{"role": "user", "content": prompt}],
            )
            raw = response.content[0].text.strip()
            # JSON 코드블록이 있으면 제거
            import re
            raw = re.sub(r"^```(?:json)?\s*", "", raw)
            raw = re.sub(r"\s*```$", "", raw)
            ranked = json.loads(raw)
            if not isinstance(ranked, list) or len(ranked) < 1:
                raise ValueError(f"Invalid response: expected list, got {type(ranked)}")
            # rank 필드 재정렬
            ranked.sort(key=lambda x: -x.get("importance_score", 0))
            for i, item in enumerate(ranked):
                item["rank"] = i + 1
            print(f"[run_analyst] STEP4: {len(ranked)} items ranked")
            return ranked
        except Exception as e:
            print(f"[run_analyst] STEP4 attempt {attempt+1} failed: {e}")
            if attempt < 2:
                time.sleep(5)

    raise RuntimeError("STEP 4 failed after 3 attempts")


def summarize_item(item: dict, client: anthropic.Anthropic) -> dict:
    """STEP 5: 개별 항목 요약 생성."""
    fetched_text = fetch_url_text(item.get("url", ""))
    source_text = fetched_text if len(fetched_text) > 200 else item.get("abstract", "")

    prompt = f"""당신은 로보틱스 전문 기자입니다. 한국어로 작성하세요.
아래 로보틱스 콘텐츠를 전문가 독자를 위해 요약하세요.

제목: {item.get('title', '')}
카테고리: {item.get('category', '')}
출처: {item.get('source', '')}
원문 내용: {source_text[:2500]}

다음 JSON 형식으로만 반환하세요 (마크다운 없이):
{{
  "brief_lines": ["핵심 내용 1~2줄", "방법론 또는 주요 수치 1줄", "함의점 또는 산업적 의미 1~2줄"],
  "full_summary": "300자 이내 상세 요약. 기술적 세부사항 포함.",
  "key_figures": "주요 인물명, 소속, 핵심 수치 (없으면 빈 문자열)",
  "methodology": "핵심 방법론, 아키텍처, 기술 스택 (없으면 빈 문자열)"
}}"""

    for attempt in range(3):
        try:
            response = client.messages.create(
                model="claude-sonnet-4-6",
                max_tokens=1024,
                messages=[{"role": "user", "content": prompt}],
            )
            raw = response.content[0].text.strip()
            import re
            raw = re.sub(r"^```(?:json)?\s*", "", raw)
            raw = re.sub(r"\s*```$", "", raw)
            summary = json.loads(raw)
            return {**item, **summary}
        except Exception as e:
            print(f"[run_analyst] STEP5 item '{item.get('id','')}' attempt {attempt+1}: {e}")
            if attempt < 2:
                time.sleep(3)

    print(f"[run_analyst] STEP5 item '{item.get('id','')}' SKIPPED after 3 failures")
    return None


def main(deduped_path: str, rubric_path: str, exclusion_path: str, output_dir: str) -> str:
    client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

    with open(deduped_path, encoding="utf-8") as f:
        items = json.load(f)
    rubric = Path(rubric_path).read_text(encoding="utf-8")
    exclusion = Path(exclusion_path).read_text(encoding="utf-8")

    output_path = Path(output_dir)

    # STEP 4: Ranking
    print(f"[run_analyst] STEP4 starting with {len(items)} items...")
    ranked = rank_items(items, rubric, exclusion, client)

    ranked_file = output_path / "step4_ranked.json"
    with open(ranked_file, "w", encoding="utf-8") as f:
        json.dump(ranked, f, ensure_ascii=False, indent=2)
    print(f"[run_analyst] step4_ranked.json → {ranked_file}")

    # STEP 5: Summarize
    print(f"[run_analyst] STEP5 summarizing {len(ranked)} items...")
    summarized = []
    for item in ranked:
        result = summarize_item(item, client)
        if result:
            summarized.append(result)
        time.sleep(1)

    if not summarized:
        raise RuntimeError("STEP 5: All items failed summarization")

    summarized_file = output_path / "step5_summarized.json"
    with open(summarized_file, "w", encoding="utf-8") as f:
        json.dump(summarized, f, ensure_ascii=False, indent=2)
    print(f"[run_analyst] step5_summarized.json → {summarized_file} ({len(summarized)} items)")

    return str(summarized_file)


if __name__ == "__main__":
    if len(sys.argv) < 5:
        print("Usage: run_analyst.py <step3_deduped.json> <rubric.md> <exclusion.json> <output_dir>")
        sys.exit(1)
    result = main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4])
    print(f"OUTPUT: {result}")
