# 셋업 가이드 — Robotics Intelligence Brief Agent

## 1. GitHub 저장소 생성 및 코드 푸시

```bash
cd "robotics-brief-agent"
git init
git add .
git commit -m "feat: initial robotics brief agent setup"
git remote add origin https://github.com/<YOUR_USERNAME>/robotics-brief-agent.git
git push -u origin main
```

## 2. API 키 발급 체크리스트

| 서비스 | 발급 방법 | 비용 |
|--------|----------|------|
| **Gmail App Password** | Google 계정 → 보안 → 2단계 인증 → 앱 비밀번호 | 무료 |
| **Anthropic API** | console.anthropic.com | 사용량 기반 (월 $20~50 예상) |
| **Semantic Scholar** | semanticscholar.org/product/api | 무료 (등록 필요) |
| **X/Twitter Bearer** | developer.twitter.com → Free 티어 | 무료 |
| **YouTube Data API** | Google Cloud Console → APIs & Services | 무료 (일 10,000 quota) |
| **GitHub Token** | GitHub → Settings → Personal access tokens | 무료 |

## 3. GitHub Secrets 등록

저장소 → Settings → Secrets and variables → Actions → New repository secret

| Secret 이름 | 값 |
|------------|-----|
| `GMAIL_SMTP_USER` | boki@hyundai.com |
| `GMAIL_SMTP_APP_PASSWORD` | Gmail 앱 비밀번호 |
| `ANTHROPIC_API_KEY` | sk-ant-... |
| `SEMANTIC_SCHOLAR_API_KEY` | (없으면 빈 문자열) |
| `TWITTER_BEARER_TOKEN` | AAAA... |
| `YOUTUBE_DATA_API_KEY` | AIzaS... |
| `GITHUB_TOKEN` | ※ Actions에서 자동 제공됨, 별도 등록 불필요 |

## 4. Gmail IMAP 활성화

피드백 회신 기능을 위해:
1. Gmail → 설정 → 전달 및 POP/IMAP
2. IMAP 액세스: **사용** 선택 후 저장

## 5. 첫 실행 테스트 (Dry Run)

GitHub Actions → daily_brief.yml → Run workflow → `dry_run: true`

이메일 발송 없이 HTML만 생성됩니다.
Artifacts에서 `brief-output-YYYY-MM-DD/email_body.html` 다운로드하여 확인.

## 6. 자동 스케줄 확인

`.github/workflows/daily_brief.yml`:
```yaml
cron: "0 23 * * *"   # 매일 UTC 23:00 = KST 08:00
```

## 7. 로컬 테스트 (선택)

```bash
# 환경변수 설정
cp .env.example .env
# .env 파일에 실제 값 채우기

# 의존성 설치
pip install -r requirements.txt

# STEP 1~3 테스트
cd .claude/skills/source-collector/scripts
python collect_all.py ../references/sources_config.json ../../../../output/test

cd ../../quant-filter/scripts
python quant_filter.py ../../../../output/test/step1_raw.json ../../../../output/test/step2_filtered.json
python dedup.py ../../../../output/test/step2_filtered.json ../../../../output/test/step3_deduped.json

# STEP 4~5 테스트
cd ../../../..
python run_analyst.py output/test/step3_deduped.json docs/importance_rubric.md docs/exclusion_list.json output/test

# STEP 6~7 테스트 (발송 포함)
cd .claude/skills/email-dispatcher/scripts
python gmail_sender.py ../../../../output/test/step5_summarized.json ../../../../output/test boki@hyundai.com
```

## 8. 피드백 사용법

브리핑 이메일을 받으면 **회신**으로 자유롭게 피드백을 보내세요.
다음 날 STEP 0에서 자동으로 반영됩니다.

예시:
- "오늘 2번 논문은 벤치마크만 있고 새로운 게 없어요"
- "앞으로 조달/공급망 뉴스는 빼주세요"
- "Jim Fan 트윗은 항상 최상위로"
- "강화학습 관련 소식을 더 넣어주세요"
