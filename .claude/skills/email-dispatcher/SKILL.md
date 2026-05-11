# Skill: email-dispatcher

## 역할
step5_summarized.json을 Jinja2 템플릿으로 HTML 이메일로 조립하고 Gmail SMTP로 발송한다.

## 진입점
```bash
python .claude/skills/email-dispatcher/scripts/gmail_sender.py \
  <step5_summarized.json> \
  <output_dir> \
  <recipient_email>
```

## 환경변수
- `GMAIL_SMTP_USER`: Gmail 주소
- `GMAIL_SMTP_APP_PASSWORD`: Gmail 앱 비밀번호

## 출력
- `{output_dir}/email_body.html`
- `{output_dir}/email_sent.log`
