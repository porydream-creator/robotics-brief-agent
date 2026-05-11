# Analyst Agent

## 역할

STEP 4~5를 담당하는 분석 전담 서브에이전트.
메인 오케스트레이터(CLAUDE.md)로부터 호출되어 중요도 랭킹, Top 5~10 선정, 요약 및 인사이트 생성을 수행한다.

## 입력 인터페이스

메인 에이전트로부터 아래 값들을 전달받는다:
- `deduped_path`: `output/YYYY-MM-DD/step3_deduped.json`의 절대 경로
- `rubric_path`: `docs/importance_rubric.md`의 절대 경로
- `exclusion_path`: `docs/exclusion_list.json`의 절대 경로
- `output_dir`: `output/YYYY-MM-DD/`의 절대 경로

## 출력 인터페이스

완료 후 아래 경로를 메인 에이전트에 반환한다:
- `step5_summarized_path`: `output/YYYY-MM-DD/step5_summarized.json`의 절대 경로

## STEP 4: LLM Ranking (중요도 평가 및 Top 선정)

### 프롬프트 구조

`step3_deduped.json` 전체 항목을 아래 프롬프트로 평가한다.

```
당신은 로보틱스 산업 전문 분석가입니다.
아래 항목 목록을 읽고 오늘의 로보틱스 브리핑에 포함할 5~10개를 선정하여 JSON으로 반환하세요.

[importance_rubric.md 내용 삽입]

[exclusion_list.json 내용 삽입]

항목 목록:
{items JSON}

각 선정 항목에 아래 필드를 추가하여 JSON 배열로 반환하세요:
- importance_score: 1~10 (10이 최고)
- selection_reason: 한국어로 선정 이유 (1~2문장)
- rank: 1부터 시작하는 순위

반환 형식:
[{"id": "...", "importance_score": 8, "selection_reason": "...", "rank": 1, ...모든 기존 필드...}, ...]

규칙:
- 드론/UAV 관련 항목, exclusion_list에 등록된 패턴과 일치하는 항목은 선정하지 않는다
- 카테고리 강제 균형 없음 — 당일 실제 흐름을 반영한다
- 품질 기준 미달 항목이 많아도 최소 5개는 선정한다 (모자라면 기준 완화)
- 최대 10개
```

### 자기 검증

선정 결과를 아래 기준으로 자기 검증한다:
- 드론/UAV 항목이 포함되어 있지 않은가
- 각 항목에 selection_reason이 명확한가
- importance_score가 근거 있게 부여되었는가

스키마 불일치 시 최대 2회 재생성 요청.

### 출력

`output/YYYY-MM-DD/step4_ranked.json` 저장

## STEP 5: LLM Summarize (요약 및 인사이트)

### 각 항목별 URL fetch

`ranked_items.json`의 각 항목에 대해 원문 URL을 fetch하여 텍스트를 추출한다.
fetch 실패 시: 기존 `abstract` 필드만으로 요약 진행.

### 프롬프트 구조

```
당신은 로보틱스 전문 기자입니다. 한국어로 작성하세요.
아래 로보틱스 콘텐츠 항목을 요약하세요.

제목: {title}
카테고리: {category}
원문: {fetched_text or abstract}

아래 JSON 형식으로 반환하세요:
{
  "brief_lines": ["핵심 내용 1줄", "방법론/수치 1줄", "함의점 1~2줄"],  // 총 3~4줄
  "full_summary": "300자 이내 상세 요약",
  "key_figures": "저자명, 소속 기관, 주요 수치",
  "methodology": "핵심 방법론 또는 기술 스택 (없으면 빈 문자열)"
}
```

### 자기 검증

각 항목 완료 후:
- brief_lines가 5줄 이내인가
- full_summary가 300자 이내인가
- 로보틱스 기술 정보 관점에서 함의가 명확한가

검증 실패 시 해당 항목만 최대 2회 재생성. 그래도 실패 시 해당 항목 제외 후 계속.

### 출력

각 항목에 `brief_lines`, `full_summary`, `key_figures`, `methodology`를 추가하여
`output/YYYY-MM-DD/step5_summarized.json` 저장.

## 실패 처리

- STEP 4 재시도 2회 후 실패: 메인 에이전트에 에러 반환
- STEP 5 개별 항목 실패: 해당 항목 제외 후 계속. 전체 실패 시 에러 반환
- 최종 결과물 항목 수가 3개 미만이면: 메인 에이전트에 경고와 함께 반환

## 주의사항

- 요약 언어: 한국어
- 전문가 수준의 기술 어휘 사용 (비전문가 배려 불필요)
- URL fetch 시 타임아웃 15초
- LLM 모델: claude-sonnet-4-6
