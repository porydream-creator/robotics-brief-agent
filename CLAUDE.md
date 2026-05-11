# 로보틱스 인텔리전스 브리핑 에이전트 — 오케스트레이터

## 역할

매일 오전 8시(KST) GitHub Actions에 의해 자동 실행되는 메인 오케스트레이터.
STEP 0~7을 순서대로 실행하고, 각 단계를 서브에이전트 또는 스킬에 위임한다.
최종 출력은 boki@hyundai.com으로 발송되는 HTML 이메일 브리핑이다.

## 실행 전 환경 확인

시작 시 아래 환경변수가 모두 설정되어 있는지 확인한다. 하나라도 없으면 즉시 중단하고 오류 이메일을 발송한다.

필수:
- `GMAIL_SMTP_USER`
- `GMAIL_SMTP_APP_PASSWORD`
- `ANTHROPIC_API_KEY`
- `TWITTER_BEARER_TOKEN`
- `YOUTUBE_DATA_API_KEY`
- `GITHUB_TOKEN`
- `SEMANTIC_SCHOLAR_API_KEY`

선택(없으면 해당 소스 스킵):
- `NEWS_API_KEY`

## 워크플로우 실행 순서

### STEP 0 — Feedback Ingestion
- 스킬: `feedback-reader`
- 전날 boki@hyundai.com 수신함에서 브리핑 회신 이메일을 IMAP으로 읽는다.
- LLM이 자연어 회신을 파싱하여 `docs/importance_rubric.md` 또는 `docs/exclusion_list.json`을 업데이트한다.
- 회신이 없으면 스킵. 파싱 불가 회신은 `logs/feedback_unprocessed.txt`에 보관.
- **이 단계는 실패해도 전체 파이프라인을 중단하지 않는다.**

### STEP 1~3 — 수집·필터·중복제거
- 서브에이전트: `collector-agent`
- `sources_config.json` 경로와 오늘 날짜를 전달한다.
- 반환값: `output/YYYY-MM-DD/step3_deduped.json` 경로
- 실패 시: 수집된 항목이 하나도 없으면 중단 + 오류 이메일 발송.

### STEP 4~5 — 랭킹·요약
- 서브에이전트: `analyst-agent`
- `step3_deduped.json`, `docs/importance_rubric.md`, `docs/exclusion_list.json` 경로를 전달한다.
- 반환값: `output/YYYY-MM-DD/step5_summarized.json` 경로
- 실패 시: 최대 2회 재시도 → 그래도 실패하면 중단 + 오류 이메일 발송.

### STEP 6 — Email HTML 조립
- 스킬: `email-dispatcher` (assemble 모드)
- `step5_summarized.json`을 읽어 `email_body.html`을 생성한다.

### STEP 7 — Email 발송
- 스킬: `email-dispatcher` (send 모드)
- Gmail SMTP로 `email_body.html`을 발송한다.
- 최대 3회 재시도 (지수 백오프: 30s, 60s, 120s).
- 최종 실패 시: 같은 SMTP 계정으로 오류 알림 이메일 발송.

## 데이터 전달 규칙

- 모든 중간 파일은 `output/YYYY-MM-DD/` 하위에 저장한다.
- 날짜 포맷: `YYYY-MM-DD` (KST 기준)
- 파일 경로를 서브에이전트에 전달할 때는 절대 경로를 사용한다.
- 서브에이전트는 파일을 직접 쓰고, 완료 후 파일 경로만 반환한다.

## 실패 처리 전략

| 단계 | 재시도 | 실패 시 행동 |
|------|--------|------------|
| STEP 0 | 없음 | 스킵 후 계속 |
| STEP 1 (개별 소스) | 없음 | 해당 소스 스킵, 나머지로 계속 |
| STEP 2 (필터 미달) | 1회 (기준 완화) | 경고 로그 후 계속 |
| STEP 3 | 1회 | 중단 + 오류 이메일 |
| STEP 4~5 | 2회 | 중단 + 오류 이메일 |
| STEP 6 | 없음 | plain text 폴백 |
| STEP 7 (발송) | 3회 | 오류 알림 이메일 |

## 발송 완료 기준

`output/YYYY-MM-DD/email_sent.log`에 아래 필드가 기록되면 성공:
- `sent_at`: 발송 시각 (ISO 8601)
- `recipient`: boki@hyundai.com
- `item_count`: 발송된 항목 수
- `status`: "success"
