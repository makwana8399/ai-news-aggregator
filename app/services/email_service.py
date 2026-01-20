import os
import smtplib
import html
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from dotenv import load_dotenv
import markdown

load_dotenv()

MY_EMAIL = os.getenv("MY_EMAIL")
MY_EMAIL_PASSWORD = os.getenv("MY_EMAIL_PASSWORD")


def send_email(
    subject: str,
    body_text: str,
    body_html: str = None,
    recipients: list | None = None,
):

    if not MY_EMAIL:
        raise ValueError("MY_EMAIL environment variable is not set")

    if not MY_EMAIL_PASSWORD:
        raise ValueError("MY_EMAIL_PASSWORD environment variable is not set")

    if recipients is None:
        recipients = [MY_EMAIL]

    recipients = [r for r in recipients if r]
    if not recipients:
        raise ValueError("No valid recipients provided")


    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = MY_EMAIL
    msg["To"] = ", ".join(recipients)

    msg.attach(MIMEText(body_text, "plain"))

    if body_html:
        msg.attach(MIMEText(body_html, "html"))

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as smtp:
        smtp.login(MY_EMAIL, MY_EMAIL_PASSWORD)
        smtp.sendmail(MY_EMAIL, recipients, msg.as_string())


def markdown_to_html(markdown_text: str) -> str:
    html_body = markdown.markdown(markdown_text, extensions=["extra", "nl2br"])
    return f"""<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
body {{
    font-family: Arial, sans-serif;
    max-width: 600px;
    margin: auto;
    color: #333;
}}
a {{ color: #0066cc; }}
hr {{ border: none; border-top: 1px solid #eee; margin: 20px 0; }}
</style>
</head>
<body>
{html_body}
</body>
</html>"""


def digest_to_html(digest_response) -> str:
    from app.agent.email_agent import EmailDigestResponse

    if not isinstance(digest_response, EmailDigestResponse):
        return markdown_to_html(
            digest_response.to_markdown()
            if hasattr(digest_response, "to_markdown")
            else str(digest_response)
        )

    parts = []
    parts.append(f"<p><strong>{html.escape(digest_response.introduction.greeting)}</strong></p>")
    parts.append(f"<p>{html.escape(digest_response.introduction.introduction)}</p>")
    parts.append("<hr>")

    for article in digest_response.articles:
        parts.append(f"<h3>{html.escape(article.title)}</h3>")
        parts.append(markdown.markdown(article.summary, extensions=["extra", "nl2br"]))
        if article.url:
            parts.append(f'<p><a href="{html.escape(article.url)}">Read more →</a></p>')
        parts.append("<hr>")

    return markdown_to_html("\n".join(parts))


def send_email_to_self(subject: str, body: str):
    send_email(subject=subject, body_text=body, recipients=[MY_EMAIL])


if __name__ == "__main__":
    send_email_to_self("Test Email", "Hello! Email system is working ✅")
   
