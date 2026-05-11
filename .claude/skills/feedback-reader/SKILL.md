# Skill: feedback-reader

## 역할
STEP 0. IMAP으로 이메일 회신 피드백을 읽고 LLM이 자연어 파싱하여
importance_rubric.md 및 exclusion_list.json을 업데이트한다.

## 진입점
```bash
python .claude/skills/feedback-reader/scripts/imap_reader.py \
  <docs_dir> \
  <logs_dir>
```

## 환경변수
- `GMAIL_SMTP_USER`: IMAP 접속 계정
- `GMAIL_SMTP_APP_PASSWORD`: Gmail 앱 비밀번호 (IMAP 접속에도 동일하게 사용)
- `ANTHROPIC_API_KEY`: LLM 파싱용

## 동작
1. `Re: [Robotics Brief]`로 시작하는 최근 36시간 이내 회신 수집
2. LLM이 자연어 파싱 → rubric_updates / exclusion_updates 추출
3. 해당 파일 업데이트 후 로그 기록
4. 파싱 불가 회신 → `logs/feedback_unprocessed.txt` 보관
