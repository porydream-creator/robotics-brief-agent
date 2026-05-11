"""
이메일 회신 피드백 처리 (STEP 0).
Gmail IMAP으로 전날 브리핑 회신을 읽고, LLM이 자연어 파싱하여
importance_rubric.md 또는 exclusion_list.json을 업데이트한다.
"""

import email
import imaplib
import json
import os
import sys
from datetime import datetime, timezone, timedelta
from pathlib import Path

import anthropic


IMAP_HOST = "imap.gmail.com"
IMAP_PORT = 993
BRIEF_SUBJECT_PREFIX = "[Robotics Brief]"


def fetch_replies(smtp_user: str, app_password: str, since_hours: int = 36) -> list[dict]:
    """브리핑 회신 이메일을 IMAP으로 수집한다."""
    replies = []
    cutoff = datetime.now(timezone.utc) - timedelta(hours=since_hours)
    cutoff_str = cutoff.strftime("%d-%b-%Y")

    try:
        mail = imaplib.IMAP4_SSL(IMAP_HOST, IMAP_PORT)
        mail.login(smtp_user, app_password)
        mail.select("INBOX")

        # Re: [Robotics Brief] 로 시작하는 회신 검색
        _, msg_ids = mail.search(None, f'(SINCE "{cutoff_str}" SUBJECT "Re: {BRIEF_SUBJECT_PREFIX}")')
        ids = msg_ids[0].split() if msg_ids and msg_ids[0] else []

        for msg_id in ids:
            _, msg_data = mail.fetch(msg_id, "(RFC822)")
            raw = msg_data[0][1]
            msg = email.message_from_bytes(raw)

            subject = str(msg.get("Subject", ""))
            date_str = str(msg.get("Date", ""))
            body = ""

            if msg.is_multipart():
                for part in msg.walk():
                    ctype = part.get_content_type()
                    if ctype == "text/plain":
                        payload = part.get_payload(decode=True)
                        if payload:
                            body = payload.decode("utf-8", errors="replace")
                            break
            else:
                payload = msg.get_payload(decode=True)
                if payload:
                    body = payload.decode("utf-8", errors="replace")

            # 회신 본문에서 이전 메일 인용 제거 (> 로 시작하는 줄)
            body_lines = [l for l in body.split("\n") if not l.strip().startswith(">") and l.strip()]
            clean_body = "\n".join(body_lines).strip()

            if clean_body:
                replies.append({
                    "subject": subject,
                    "date": date_str,
                    "body": clean_body[:2000],
                })

        mail.logout()
    except Exception as e:
        print(f"[imap_reader] IMAP error: {e}")

    return replies


def parse_feedback_with_llm(replies: list[dict], rubric_content: str, exclusion_content: str, client: anthropic.Anthropic) -> dict:
    """LLM이 회신 내용을 파싱하여 rubric/exclusion 업데이트 지시를 생성한다."""
    if not replies:
        return {"rubric_updates": [], "exclusion_updates": [], "notes": "No replies"}

    replies_text = "\n\n---\n\n".join(
        f"[{r['date']}]\n{r['body']}" for r in replies
    )

    prompt = f"""당신은 로보틱스 브리핑 에이전트의 피드백 처리 시스템입니다.
사용자가 어제 받은 로보틱스 브리핑 이메일에 회신한 피드백을 분석하여,
중요도 루브릭과 제외 목록을 어떻게 업데이트해야 하는지 JSON으로 반환하세요.

현재 importance_rubric.md 내용:
{rubric_content[:1500]}

현재 exclusion_list.json 내용:
{exclusion_content[:500]}

사용자 피드백:
{replies_text}

아래 JSON 형식으로만 응답하세요 (마크다운 코드블록 없이):
{{
  "rubric_updates": [
    {{"type": "boost" | "reduce", "target": "대상 유형 설명", "reason": "이유"}}
  ],
  "exclusion_updates": [
    {{"action": "add" | "remove", "keyword": "추가/제거할 키워드", "reason": "이유"}}
  ],
  "auto_detected_persons": [
    {{"name": "이름", "affiliation": "소속", "reason": "왜 Iconic 인물인지"}}
  ],
  "notes": "전체 피드백 요약"
}}"""

    try:
        response = client.messages.create(
            model="claude-sonnet-4-6",
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        raw = response.content[0].text.strip()
        return json.loads(raw)
    except Exception as e:
        print(f"[imap_reader] LLM parse error: {e}")
        return {"rubric_updates": [], "exclusion_updates": [], "notes": f"Parse error: {e}"}


def apply_exclusion_updates(updates: list[dict], exclusion_path: Path) -> None:
    with open(exclusion_path, encoding="utf-8") as f:
        excl = json.load(f)

    domains: list[str] = excl.get("domains", [])
    patterns: list[str] = excl.get("patterns", [])

    for upd in updates:
        kw = upd.get("keyword", "").strip().lower()
        if not kw:
            continue
        if upd.get("action") == "add" and kw not in domains and kw not in patterns:
            patterns.append(kw)
            print(f"[imap_reader] Exclusion added: '{kw}'")
        elif upd.get("action") == "remove":
            domains = [d for d in domains if d != kw]
            patterns = [p for p in patterns if p != kw]
            print(f"[imap_reader] Exclusion removed: '{kw}'")

    excl["domains"] = domains
    excl["patterns"] = patterns
    with open(exclusion_path, "w", encoding="utf-8") as f:
        json.dump(excl, f, ensure_ascii=False, indent=2)


def apply_rubric_updates(updates: list[dict], rubric_path: Path) -> None:
    with open(rubric_path, encoding="utf-8") as f:
        content = f.read()

    if not updates:
        return

    timestamp = datetime.now().strftime("%Y-%m-%d")
    update_section = f"\n\n## 피드백 반영 ({timestamp})\n"
    for upd in updates:
        action = "⬆️ 가중치 상향" if upd.get("type") == "boost" else "⬇️ 가중치 하향"
        update_section += f"- {action}: {upd.get('target', '')} — {upd.get('reason', '')}\n"

    content += update_section
    with open(rubric_path, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"[imap_reader] Rubric updated with {len(updates)} changes")


def run(docs_dir: Path, logs_dir: Path) -> None:
    smtp_user = os.environ.get("GMAIL_SMTP_USER", "")
    app_password = os.environ.get("GMAIL_SMTP_APP_PASSWORD", "")
    anthropic_key = os.environ.get("ANTHROPIC_API_KEY", "")

    if not smtp_user or not app_password:
        print("[imap_reader] GMAIL credentials not set — skipping feedback step")
        return

    rubric_path = docs_dir / "importance_rubric.md"
    exclusion_path = docs_dir / "exclusion_list.json"

    rubric_content = rubric_path.read_text(encoding="utf-8") if rubric_path.exists() else ""
    exclusion_content = exclusion_path.read_text(encoding="utf-8") if exclusion_path.exists() else "{}"

    print("[imap_reader] Fetching email replies...")
    replies = fetch_replies(smtp_user, app_password)

    if not replies:
        print("[imap_reader] No replies found — skipping")
        return

    print(f"[imap_reader] {len(replies)} replies found — parsing with LLM")
    client = anthropic.Anthropic(api_key=anthropic_key)
    result = parse_feedback_with_llm(replies, rubric_content, exclusion_content, client)

    if result.get("exclusion_updates") and exclusion_path.exists():
        apply_exclusion_updates(result["exclusion_updates"], exclusion_path)

    if result.get("rubric_updates") and rubric_path.exists():
        apply_rubric_updates(result["rubric_updates"], rubric_path)

    # 처리 불가 케이스 로그
    if result.get("notes"):
        log_path = logs_dir / "feedback_processed.txt"
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(f"\n[{datetime.now().isoformat()}] {result['notes']}\n")

    print(f"[imap_reader] Feedback processing complete: {result.get('notes', '')}")


if __name__ == "__main__":
    docs = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("docs")
    logs = Path(sys.argv[2]) if len(sys.argv) > 2 else Path("logs")
    run(docs, logs)
