"""
The list of things the assistant can do
"""

from urllib.parse import quote_plus

from ai.tools import AFTER_PRIVATE, AFTER_READING, PRIVATE, WEB, Action, Tool
from services import computer
from services.whatsapp import describe


def _text(description):
    return {"type": "string", "description": description}


def _number(description):
    return {"type": "number", "description": description}


def build_tools(email, whatsapp, contacts, busy, reminders, web):

    # ----------------- Email -----------------

    def send_email(to, subject, body):

        email.require_setup()
        address = contacts.email_for(to)

        def execute():
            email.send(address, subject, body)
            return f"The email to {address} was sent."

        return Action(
            f"Send email to {address}",
            f"To: {address}\nSubject: {subject}\n\n{body}",
            execute
        )

    def check_email(limit=5, include_read=False):

        limit = max(1, min(int(limit), 15))
        emails, total = email.latest(limit, unread_only=not include_read)

        if not emails:
            return "There are no new emails."

        kind = "emails" if include_read else "unread emails"

        return f"{total} {kind}, showing the newest {len(emails)}:\n\n" + "\n\n".join(
            f"id {item['id']} | {item['from']} | {item['date']}\n"
            f"{item['subject']}\n{item['text'][:200]}"
            for item in emails
        )

    # ----------------- WhatsApp -----------------

    def send_whatsapp(to, message):

        jid, name = whatsapp.find_recipient(to)

        def execute():
            whatsapp.send(jid, message)
            return f"The WhatsApp message to {name} was sent."

        return Action(f"Send WhatsApp to {name}", f"To: {name}\n\n{message}", execute)

    def check_whatsapp(sender=""):

        messages = whatsapp.new_messages(sender)

        return describe(messages[-40:]) or (
            "No new messages. Only messages that arrived while the app was "
            "connected can be seen."
        )

    # ----------------- Busy mode -----------------

    def start_busy_mode(reason=""):

        # The reason is sent to other people, so show it.
        def execute():
            reply = busy.start(reason)
            result = f"Busy mode is on. People who write on WhatsApp get: {reply}"
            if not whatsapp.connected:
                result += (
                    "\nWARNING: WhatsApp is not connected, so nobody gets a reply "
                    "yet. Tell the user."
                )
            return result

        return Action(
            "Turn on busy mode",
            f"Automatic WhatsApp reply. Reason given: {reason or '(none)'}",
            execute,
            approval=AFTER_READING
        )

    def stop_busy_mode():

        if not busy.active:
            return "Busy mode was not on."

        missed = busy.stop()

        for message in missed:
            message.seen = True

        return "Busy mode is off. " + (
            f"Messages received meanwhile:\n{describe(missed)}" if missed
            else "Nobody wrote meanwhile."
        )

    # ----------------- Contacts and reminders -----------------

    def save_contact(name, email="", phone=""):

        return Action(
            f"Save contact {name}",
            f"Name: {name}\nEmail: {email}\nPhone: {phone}",
            lambda: contacts.save(name, email, phone),
            approval=AFTER_READING
        )

    def set_reminder(text, minutes_from_now=None, at=None):

        return Action(
            "Set a reminder",
            f"{text}\nWhen: {at or f'in {minutes_from_now} minutes'}",
            lambda: reminders.add(text, minutes_from_now, at),
            approval=AFTER_READING
        )

    def list_reminders():

        return "\n".join(
            f"{item['due'].replace('T', ' ')}: {item['text']}"
            for item in reminders.pending()
        ) or "There are no reminders."

    def cancel_reminder(text):

        return Action(
            "Cancel a reminder",
            f"Every reminder that contains: {text}",
            lambda: reminders.cancel(text),
            approval=AFTER_READING
        )

    # ----------------- Web -----------------

    def web_search(query):

        return Action(
            "Search the web",
            f"Search for: {query}",
            lambda: web.search(query),
            approval=AFTER_PRIVATE
        )

    def open_website(address):

        url = computer.clean_url(address)

        return Action(
            "Open a website",
            url,
            lambda: computer.open_website(url),
            approval=AFTER_READING
        )

    def show_search(query):

        url = f"https://www.google.com/search?q={quote_plus(query)}"

        return open_website(url)

    # ----------------- Computer -----------------

    def open_app(name):

        return Action(
            f"Open {name}",
            f"Start the app: {name}",
            lambda: computer.open_app(name),
            approval=AFTER_READING
        )

    def run_command(command):

        return Action(
            "Run a command on this computer",
            command,
            lambda: computer.run_command(command),
            voice_ok=False
        )

    # -----------------------------------------

    return [
        Tool(
            "web_search",
            "Search the internet. Use for anything current: prices, availability, "
            "news, weather, opening hours, facts you are unsure of.",
            web_search,
            {"query": _text("What to search for. Include the place if it matters.")},
            ("query",),
            reads=WEB
        ),
        Tool(
            "read_webpage",
            "Read a page found by web_search, when its summary is not enough.",
            web.read,
            {"url": _text("The exact address from the search results")},
            ("url",),
            reads=WEB
        ),
        Tool(
            "check_email",
            "Show the newest emails in the user's inbox.",
            check_email,
            {
                "limit": _number("How many, 1 to 15"),
                "include_read": {
                    "type": "boolean",
                    "description": "Also show emails that were already read",
                },
            },
            reads=PRIVATE
        ),
        Tool(
            "read_email",
            "Read one whole email.",
            lambda id: email.read(id),
            {"id": _text("The id from check_email")},
            ("id",),
            reads=PRIVATE
        ),
        Tool(
            "send_email",
            "Write and send an email. Write the complete text yourself.",
            send_email,
            {
                "to": _text("Email address, or the name of a saved contact"),
                "subject": _text("Subject"),
                "body": _text("The full text, with greeting and signature"),
            },
            ("to", "subject", "body")
        ),
        Tool(
            "check_whatsapp",
            "Show new WhatsApp messages.",
            check_whatsapp,
            {"sender": _text("Only messages from this person (optional)")},
            reads=PRIVATE
        ),
        Tool(
            "send_whatsapp",
            "Send a WhatsApp message.",
            send_whatsapp,
            {
                "to": _text("Contact name, or phone number with country code"),
                "message": _text("The message text"),
            },
            ("to", "message")
        ),
        Tool(
            "start_busy_mode",
            "Use when the user says they are busy or do not want to be disturbed. "
            "Answers WhatsApp messages automatically and stays quiet.",
            start_busy_mode,
            {"reason": _text(
                "Only if the user gave one. Other people will read it, "
                "e.g. 'in a meeting until 5'"
            )}
        ),
        Tool(
            "stop_busy_mode",
            "Use when the user is no longer busy. Returns the missed messages.",
            stop_busy_mode,
            reads=PRIVATE
        ),
        Tool(
            "save_contact",
            "Save a person's email address or phone number.",
            save_contact,
            {
                "name": _text("Name"),
                "email": _text("Email address"),
                "phone": _text("Phone number with country code"),
            },
            ("name",)
        ),
        Tool(
            "set_reminder",
            "Remind the user later. Give minutes_from_now or at.",
            set_reminder,
            {
                "text": _text("What to remind them of"),
                "minutes_from_now": _number("Minutes from now"),
                "at": _text("Date and time as YYYY-MM-DD HH:MM"),
            },
            ("text",)
        ),
        Tool("list_reminders", "List the reminders.", list_reminders),
        Tool(
            "cancel_reminder",
            "Cancel a reminder.",
            cancel_reminder,
            {"text": _text("Words from the reminder")},
            ("text",)
        ),
        Tool(
            "open_app",
            "Open a program on this computer.",
            open_app,
            {"name": _text("Name of the app, e.g. Firefox")},
            ("name",)
        ),
        Tool(
            "open_website",
            "Open a website in the browser for the user to look at, "
            "e.g. facebook.com or youtube.com.",
            open_website,
            {"address": _text("Web address")},
            ("address",)
        ),
        Tool(
            "show_search",
            "Open search results in the browser. Only when the user wants to see "
            "them; to answer a question use web_search.",
            show_search,
            {"query": _text("What to search for")},
            ("query",)
        ),
        Tool(
            "find_files",
            "Find files by name on this computer.",
            computer.find_files,
            {
                "name": _text("Part of the file name"),
                "folder": _text("Folder to search (default: the home folder)"),
            },
            ("name",),
            reads=PRIVATE
        ),
        Tool(
            "read_file",
            "Read a text file on this computer.",
            computer.read_file,
            {"path": _text("Full path")},
            ("path",),
            reads=PRIVATE
        ),
        Tool(
            "run_command",
            "Run a terminal command, when no other tool can do the task.",
            run_command,
            {"command": _text("The command")},
            ("command",),
            reads=PRIVATE
        ),
    ]
