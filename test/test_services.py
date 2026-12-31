import datetime
import imaplib
import os
import smtplib
import subprocess
import sys
import time
from email.message import EmailMessage
from types import SimpleNamespace

import pytest

from ai.tools import ToolError
from services import computer
from services.contacts import ContactBook, clean_phone
from services.email_client import EmailClient, body_text
from services.reminders import Reminders
from services.webpage import WebSearch, html_to_text


# ----------------- Contacts -----------------


@pytest.mark.parametrize("phone, digits", [
    ("+880 1712-345678", "8801712345678"),
    ("008801712345678", "8801712345678"),
    ("01712345678", "8801712345678"),
])
def test_phone_numbers(phone, digits):
    assert clean_phone(phone, "880") == digits


def test_bad_phone_numbers():
    with pytest.raises(ToolError, match="country code"):
        clean_phone("01712345678")
    with pytest.raises(ToolError):
        clean_phone("123")


def test_contacts(tmp_path):

    book = ContactBook(tmp_path / "contacts.json", "880")
    book.save("Rahim Uddin", email="rahim@example.com")
    book.save("rahim uddin", phone="01712345678")

    assert len(book.all()) == 1
    assert book.email_for("Rahim") == "rahim@example.com"
    assert book.email_for("a@example.com") == "a@example.com"

    with pytest.raises(ToolError):
        book.email_for("Rah")

    book.save("Rahim Khan", email="khan@example.com")

    with pytest.raises(ToolError, match="Ask which one"):
        book.email_for("Rahim")


def test_damaged_file_is_kept(tmp_path):

    file = tmp_path / "contacts.json"
    file.write_text("{broken")
    ContactBook(file).save("A", email="a@example.com")

    assert file.with_suffix(".damaged").read_text() == "{broken"


# ----------------- Email -----------------


def mailbox():
    return EmailClient("me@example.com", "secret", "imap.test", "smtp.test")


def test_email_needs_setup():
    with pytest.raises(ToolError, match="not set up"):
        EmailClient("", "", "", "").send("a@example.com", "s", "b")


def test_send_email(monkeypatch):

    sent = []

    class FakeSMTP:
        def __init__(self, *args, **options): pass
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def login(self, *login): sent.append(login)
        def send_message(self, message): sent.append(message)

    monkeypatch.setattr(smtplib, "SMTP_SSL", FakeSMTP)
    mailbox().send("a@example.com", "Hi\nBcc: evil@example.com", "Body\n")

    assert sent[0] == ("me@example.com", "secret")
    assert sent[1]["To"] == "a@example.com"
    assert sent[1]["Bcc"] is None
    assert sent[1].get_content() == "Body\n"


def test_read_email(monkeypatch):

    message = EmailMessage()
    message["From"] = "Rahim <rahim@example.com>"
    message["Subject"] = "Héllo"
    message.set_content("<style>x</style><p>See <b>you</b></p>", subtype="html")

    class FakeIMAP:
        def __init__(self, *args, **options): pass
        def __enter__(self): return self
        def __exit__(self, *args): pass
        def login(self, *login): pass
        def select(self, box, readonly): assert readonly
        def uid(self, command, *args):
            if command == "SEARCH":
                return "OK", [b"1 2 3"]
            return "OK", [(b"header", message.as_bytes()), b")"]

    monkeypatch.setattr(imaplib, "IMAP4_SSL", FakeIMAP)
    emails, total = mailbox().latest(2)

    assert total == 3
    assert [item["id"] for item in emails] == ["3", "2"]
    assert (emails[0]["subject"], emails[0]["text"]) == ("Héllo", "See you")
    assert "See you" in mailbox().read("3")

    with pytest.raises(ToolError):
        mailbox().read("1 (FLAGS)")


def test_email_without_text():
    assert body_text(EmailMessage()) == "(no text)"


# ----------------- Web -----------------


def test_html_to_text():

    page = "<head><title>t</title></head><nav>menu</nav><p>One</p><script>x()</script>Two"

    assert html_to_text(page) == "One\nTwo"


def test_only_found_pages_can_be_read():
    with pytest.raises(ToolError, match="only read pages"):
        WebSearch().read("https://example.com/?secret=1")


# ----------------- Reminders -----------------


def test_reminders(tmp_path):

    reminders = Reminders(tmp_path / "reminders.json", on_due=None)
    now = datetime.datetime.now()
    reminders.add("tea", minutes=0.0001)
    reminders.add("call", at=str(now + datetime.timedelta(days=1)))

    due = []
    while not due:
        due = reminders.take_due()

    assert [item["text"] for item in due] == ["tea"]
    assert [item["text"] for item in reminders.pending()] == ["call"]

    reminders.cancel("Call")
    assert reminders.pending() == []

    for wrong in ({}, {"minutes": "soon"}, {"minutes": -5}, {"at": "tomorrow"}):
        with pytest.raises(ToolError):
            reminders.add("x", **wrong)


# ----------------- Computer -----------------


def test_only_web_addresses_can_be_opened():

    assert computer.clean_url("facebook.com") == "https://facebook.com"

    for url in ("file:///etc/passwd", "javascript://x", "https://"):
        with pytest.raises(ToolError):
            computer.clean_url(url)


def test_files(tmp_path):

    (tmp_path / "Report.txt").write_text("numbers")

    assert computer.find_files("report", tmp_path).endswith("Report.txt")
    assert computer.read_file(tmp_path / "Report.txt") == "numbers"

    for private in (tmp_path / ".env", computer.DATA_DIR / "whatsapp.db"):
        with pytest.raises(ToolError, match="private"):
            computer.read_file(private)


def test_files_of_the_user_are_found_first(tmp_path):

    programs = tmp_path / "AppData/Local"
    deep = tmp_path / "anaconda3/pkgs/old"
    documents = tmp_path / "Documents"

    for folder in (programs, deep, documents):
        folder.mkdir(parents=True)

    for number in range(25):
        (programs / f"report {number}.txt").touch()
        (deep / f"report {number}.txt").touch()

    (documents / "Report.txt").touch()

    found = computer.find_files("report", tmp_path).splitlines()

    assert found[0] == str(documents / "Report.txt")
    assert not any(file.startswith(str(programs)) for file in found)


def test_commands():
    assert computer.run_command("echo hi") == "Exit code 0.\nhi"
    assert computer.run_command("exit 3").startswith("Exit code 3")


@pytest.mark.skipif(sys.platform != "win32", reason="this problem exists only on Windows")
def test_commands_do_not_hang_on_windows(monkeypatch, tmp_path):

    monkeypatch.setattr(computer, "COMMAND_SECONDS", 1)
    python = f'"{sys.executable}" -c'
    file = tmp_path / "still_running.txt"
    start = time.monotonic()

    # A program that stays open is not waited for.
    computer.run_command(f'start "" /b {python} "import time; time.sleep(6)"')

    # When the time is up, the program is stopped and not only the shell.
    with pytest.raises(ToolError, match="stopped"):
        computer.run_command(f'{python} "import time; time.sleep(4); open(r\'{file}\', \'w\')"')

    assert time.monotonic() - start < 4
    time.sleep(4)
    assert not file.exists()


def test_unknown_app():
    with pytest.raises(ToolError):
        computer.open_app("no such app anywhere")


def test_windows_apps(monkeypatch, tmp_path):

    menu = tmp_path / "Microsoft/Windows/Start Menu/Programs"
    menu.mkdir(parents=True)
    (menu / "Firefox.lnk").touch()
    (menu / "Photoshop.lnk").touch()

    opened = []
    store = "Photos\tMicrosoft.Windows.Photos_8wekyb3d8bbwe!App\r\nক্যালকুলেটর\tCalculator!App\r\n"

    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setenv("PROGRAMDATA", str(tmp_path / "nothing"))
    monkeypatch.setattr(os, "startfile", opened.append, raising=False)
    monkeypatch.setattr(subprocess, "CREATE_NO_WINDOW", 0, raising=False)
    monkeypatch.setattr(subprocess, "Popen", opened.append)
    monkeypatch.setattr(
        subprocess, "run", lambda *args, **options: SimpleNamespace(stdout=store.encode())
    )

    for name in ("Firefox", "photos", "ক্যালকুলেটর"):
        computer.open_app(name)

    assert opened == [
        menu / "Firefox.lnk",
        ["explorer.exe", "shell:AppsFolder\\Microsoft.Windows.Photos_8wekyb3d8bbwe!App"],
        ["explorer.exe", "shell:AppsFolder\\Calculator!App"],
    ]

    # Without the list of Store apps, the shortcuts still work.
    def blocked(*args, **options):
        raise FileNotFoundError("powershell")

    monkeypatch.setattr(subprocess, "run", blocked)
    computer.open_app("photosh")

    assert opened[-1] == menu / "Photoshop.lnk"
