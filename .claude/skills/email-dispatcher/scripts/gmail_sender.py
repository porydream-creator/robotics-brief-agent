"""
Gmail SMTP 발송 + HTML 이메일 조립 (STEP 6, 7).
Jinja2 템플릿으로 HTML 이메일을 생성하고 Gmail SMTP로 발송한다.
"""

import json
import os
import smtplib
import sys
import time
from datetime import datetime, timezone
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from pathlib import Path

from jinja2 import Environment, FileSystemLoader


SMTP_HOST = "smtp.gmail.com"
SMTP_PORT = 587
TEMPLATE_NAME = "email_template.html.jinja"

CAT_ICONS = {"P": "📄", "S": "📋", "N": "📰", "H": "👤"}
CAT_NAMES = {"P": "논문", "S": "세미나", "N": "뉴스", "H": "인력"}


def load_summarized(path: str) -> list[dict]:
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def build_category_summary(items: list[dict]) -> str:
    counts: dict[str, int] = {}
    for item in items:
        cat = item.get("category", "?")
        counts[cat] = counts.get(cat, 0) + 1
    parts = []
    for cat in ["P", "S", "N", "H"]:
        if cat in counts:
            parts.append(f"{CAT_ICONS.get(cat, '')} {CAT_NAMES.get(cat, cat)} {counts[cat]}건")
    return " · ".join(parts)


def assemble_html(items: list[dict], template_dir: Path, date_str: str) -> str:
    env = Environment(loader=FileSystemLoader(str(template_dir)), autoescape=True)
    template = env.get_template(TEMPLATE_NAME)

    # 카테고리별로 정렬: P → S → N → H
    cat_order = {"P": 0, "S": 1, "N": 2, "H": 3}
    sorted_items = sorted(items, key=lambda x: (cat_order.get(x.get("category", "Z"), 9), -x.get("importance_score", 0)))

    html = template.render(
        subject=f"[Robotics Brief] {date_str}",
        date_str=date_str,
        total_count=len(items),
        category_summary=build_category_summary(items),
        items=sorted_items,
    )
    return html


def send_email(html_body: str, subject: str, recipient: str) -> None:
    smtp_user = os.environ["GMAIL_SMTP_USER"]
    smtp_password = os.environ["GMAIL_SMTP_APP_PASSWORD"]

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = smtp_user
    msg["To"] = recipient

    plain_text = "이 이메일을 읽으려면 HTML을 지원하는 이메일 클라이언트가 필요합니다."
    msg.attach(MIMEText(plain_text, "plain", "utf-8"))
    msg.attach(MIMEText(html_body, "html", "utf-8"))

    for attempt in range(3):
        try:
            with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30) as server:
                server.ehlo()
                server.starttls()
                server.login(smtp_user, smtp_password)
                server.sendmail(smtp_user, recipient, msg.as_bytes(utf8=True))
            print(f"[gmail_sender] Email sent to {recipient}")
            return
        except Exception as e:
            wait = 30 * (2 ** attempt)
            print(f"[gmail_sender] Attempt {attempt + 1} failed: {e}. Retrying in {wait}s...")
            if attempt < 2:
                time.sleep(wait)
            else:
                raise RuntimeError(f"Email send failed after 3 attempts: {e}") from e


def send_error_email(error_msg: str) -> None:
    """파이프라인 실패 시 오류 알림 이메일 발송."""
    try:
        smtp_user = os.environ.get("GMAIL_SMTP_USER", "")
        smtp_password = os.environ.get("GMAIL_SMTP_APP_PASSWORD", "")
        recipient = smtp_user

        msg = MIMEText(f"Robotics Brief 파이프라인 오류:\n\n{error_msg}", "plain", "utf-8")
        msg["Subject"] = f"[Robotics Brief ERROR] {datetime.now().strftime('%Y-%m-%d')}"
        msg["From"] = smtp_user
        msg["To"] = recipient

        with smtplib.SMTP(SMTP_HOST, SMTP_PORT, timeout=30) as server:
            server.ehlo()
            server.starttls()
            server.login(smtp_user, smtp_password)
            server.sendmail(smtp_user, recipient, msg.as_bytes(utf8=True))
        print(f"[gmail_sender] Error notification sent to {recipient}")
    except Exception as e:
        print(f"[gmail_sender] Failed to send error notification: {e}")


def main(summarized_path: str, output_dir: str, recipient: str) -> str:
    items = load_summarized(summarized_path)
    if not items:
        raise ValueError("No items in summarized JSON")

    date_str = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    subject = f"[Robotics Brief] {date_str} — 오늘의 {len(items)}선"

    template_dir = Path(__file__).parent
    html_body = assemble_html(items, template_dir, date_str)

    # HTML 파일 저장 (STEP 6 산출물)
    output_path = Path(output_dir)
    html_file = output_path / "email_body.html"
    with open(html_file, "w", encoding="utf-8") as f:
        f.write(html_body)
    print(f"[gmail_sender] email_body.html written → {html_file}")

    # 이메일 발송 (STEP 7)
    send_email(html_body, subject, recipient)

    # 발송 로그
    log = {
        "sent_at": datetime.now(timezone.utc).isoformat(),
        "recipient": recipient,
        "item_count": len(items),
        "subject": subject,
        "status": "success",
    }
    log_file = output_path / "email_sent.log"
    with open(log_file, "w", encoding="utf-8") as f:
        json.dump(log, f, ensure_ascii=False, indent=2)

    print(f"[gmail_sender] Log written → {log_file}")
    return str(log_file)


if __name__ == "__main__":
    if len(sys.argv) < 4:
        print("Usage: gmail_sender.py <step5_summarized.json> <output_dir> <recipient_email>")
        sys.exit(1)
    main(sys.argv[1], sys.argv[2], sys.argv[3])
