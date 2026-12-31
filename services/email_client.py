"""
Email over IMAP (reading) and SMTP (sending)
"""

import email
import email.policy
import imaplib
import re
import smtplib
import ssl
from email.message import EmailMessage
from email.utils import formatdate, make_msgid

from ai.tools import ToolError
from services.webpage import html_to_text


TIMEOUT = 20


class EmailClient:

    def __init__(self, address, password, imap_host, smtp_host, smtp_port=465):

        self.address = address
        self.password = password
        self.imap_host = imap_host
        self.smtp_host = smtp_host
        self.smtp_port = smtp_port

    # -----------------------------------------

    def require_setup(self):

        if not (self.address and self.password):
            raise ToolError(
                "Email is not set up. The user must put EMAIL_ADDRESS and "
                "EMAIL_PASSWORD in the .env file and restart the app."
            )

    # -----------------------------------------

    def send(self, to, subject, body):

        self.require_setup()

        message = EmailMessage()
        message["From"] = self.address
        message["To"] = to
        # A line break in the subject is not allowed in an email header.
        message["Subject"] = " ".join(subject.split())
        message["Date"] = formatdate(localtime=True)
        message["Message-ID"] = make_msgid(domain=self.address.split("@")[-1])
        message.set_content(body)

        context = ssl.create_default_context()

        try:

            if self.smtp_port == 465:
                server = smtplib.SMTP_SSL(
                    self.smtp_host, self.smtp_port, timeout=TIMEOUT, context=context
                )
            else:
                server = smtplib.SMTP(self.smtp_host, self.smtp_port, timeout=TIMEOUT)

            with server:
                if self.smtp_port != 465:
                    server.starttls(context=context)
                server.login(self.address, self.password)
                server.send_message(message)

        except smtplib.SMTPAuthenticationError as error:
            raise ToolError(
                "The email login was refused. Gmail needs an app password."
            ) from error

        except smtplib.SMTPRecipientsRefused as error:
            raise ToolError(f"The mail server does not accept the address {to}.") from error

        except (smtplib.SMTPException, OSError) as error:
            raise ToolError(f"The email was not sent: {error}") from error

    # -----------------------------------------

    def _open_inbox(self):

        self.require_setup()

        try:
            server = imaplib.IMAP4_SSL(
                self.imap_host, timeout=TIMEOUT, ssl_context=ssl.create_default_context()
            )
        except OSError as error:
            raise ToolError(f"I cannot reach the mail server: {error}") from error

        try:
            server.login(self.address, self.password)
            # Read-only, so checking mail never marks anything as read.
            server.select("INBOX", readonly=True)
        except imaplib.IMAP4.error as error:
            server.shutdown()
            raise ToolError(
                "The email login was refused. Gmail needs an app password."
            ) from error

        return server

    # -----------------------------------------

    def _fetch(self, server, uid):

        _, data = server.uid("FETCH", uid, "(BODY.PEEK[])")

        for part in data or []:
            if isinstance(part, tuple):
                return email.message_from_bytes(part[1], policy=email.policy.default)

        return None

    # -----------------------------------------

    def latest(self, limit=5, unread_only=True):
        """Return the newest emails, newest first."""

        with self._open_inbox() as server:

            _, data = server.uid("SEARCH", None, "UNSEEN" if unread_only else "ALL")
            uids = data[0].split() if data and data[0] else []

            emails = []

            for uid in reversed(uids[-limit:]):

                message = self._fetch(server, uid.decode())

                if message is not None:
                    emails.append({
                        "id": uid.decode(),
                        "from": str(message["From"] or ""),
                        "subject": str(message["Subject"] or "(no subject)"),
                        "date": str(message["Date"] or ""),
                        "text": body_text(message),
                    })

        return emails, len(uids)

    # -----------------------------------------

    def read(self, uid):

        if not re.fullmatch(r"\d+", str(uid)):
            raise ToolError("That is not an email id. Use an id from check_email.")

        with self._open_inbox() as server:
            message = self._fetch(server, str(uid))

        if message is None:
            raise ToolError("I cannot find that email.")

        return (
            f"From: {message['From']}\n"
            f"Subject: {message['Subject']}\n"
            f"Date: {message['Date']}\n\n"
            f"{body_text(message)}"
        )


def body_text(message):
    """Return the readable text of an email."""

    part = message.get_body(preferencelist=("plain", "html"))

    if part is None or part.get_payload() is None:
        return "(no text)"

    try:
        text = part.get_content()
    except (LookupError, UnicodeError):
        text = part.get_payload(decode=True).decode("utf-8", "replace")

    if part.get_content_subtype() == "html":
        text = html_to_text(text)

    return re.sub(r"\n\s*\n+", "\n\n", text).strip()
