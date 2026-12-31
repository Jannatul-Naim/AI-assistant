"""
WhatsApp, connected as a linked device (like WhatsApp Web)

WhatsApp has no official way for personal accounts to do this. It uses the
unofficial "neonize" library, so WhatsApp could restrict the account.
"""

import queue
import re
import threading
import time
from collections import deque
from dataclasses import dataclass

from ai.tools import ToolError
from services.contacts import clean_phone, match_name
from utils.logger import get_logger


MEDIA = {
    "imageMessage": "photo",
    "videoMessage": "video",
    "audioMessage": "voice message",
    "documentMessage": "document",
    "stickerMessage": "sticker",
    "locationMessage": "location",
    "contactMessage": "contact",
}


@dataclass
class IncomingMessage:

    chat_id: str
    chat: object
    sender: str
    text: str
    timestamp: float
    is_group: bool = False
    from_me: bool = False
    seen: bool = False


def parse_message(event):
    """Turn a library event into an IncomingMessage, or None if it is not chat."""

    from neonize.utils.message import unwrap_message

    info = event.Info
    source = info.MessageSource

    # Status updates, channels and the like are not conversations.
    if source.Chat.Server not in ("s.whatsapp.net", "lid", "g.us") or event.IsEdit:
        return None

    message = unwrap_message(event.Message)
    text = message.conversation or message.extendedTextMessage.text

    if not text:

        for name, label in MEDIA.items():
            if message.HasField(name):
                caption = getattr(getattr(message, name), "caption", "")
                text = f"[{label}] {caption}".strip()
                break
        else:
            return None     # a reaction, a deletion, a poll vote...

    timestamp = info.Timestamp

    if timestamp > 1e11:    # milliseconds
        timestamp /= 1000

    return IncomingMessage(
        chat_id=f"{source.Chat.User}@{source.Chat.Server}",
        chat=source.Chat,
        sender=info.Pushname or source.Sender.User,
        text=text,
        timestamp=timestamp,
        is_group=source.IsGroup,
        from_me=source.IsFromMe,
    )


class WhatsApp:

    def __init__(self, session_file, contacts, busy, country_code=""):

        self.session_file = session_file
        # Exists while the phone is linked, so no QR code is needed.
        self.linked_file = session_file.with_suffix(".linked")
        self.contacts = contacts
        self.busy = busy
        self.country_code = country_code

        # Set by the GUI. All are called from background threads.
        self.on_status = lambda text: None
        self.on_qr = lambda data: None
        self.on_message = lambda message: None
        self.on_auto_reply = lambda message, reply, error: None

        self.client = None
        self.connected = False
        self.thread = None
        self.lock = threading.Lock()
        self.messages = deque(maxlen=300)
        self.incoming = queue.Queue()
        self.logger = get_logger("WhatsApp")

        threading.Thread(target=self._handle_messages, daemon=True).start()

    # -----------------------------------------

    @property
    def is_linked(self):
        return self.linked_file.exists()

    # -----------------------------------------

    def connect(self):

        if self.connected:
            return

        self.thread = threading.Thread(
            target=self._run, args=(self.client, self.thread), daemon=True
        )
        self.thread.start()

    # -----------------------------------------

    def _run(self, old_client, old_thread):

        # An earlier attempt may still be waiting for a QR code to be scanned.
        if old_client is not None and old_thread.is_alive():
            old_client.stop()
            old_thread.join()

        try:
            from neonize.client import NewClient
            from neonize.events import (
                ConnectedEv, DisconnectedEv, LoggedOutEv, MessageEv
            )
        except ImportError as error:
            self.logger.error("neonize could not be loaded: %s", error)
            self.on_status(f"WhatsApp is not available: {error}")
            return

        client = NewClient(str(self.session_file), uuid="jarvis")

        @client.event(ConnectedEv)
        def connected(_, event):
            self.connected = True
            self.linked_file.touch()
            self.on_status("WhatsApp connected")

        @client.event(DisconnectedEv)
        def disconnected(_, event):
            self.connected = False
            self.on_status("WhatsApp disconnected, reconnecting...")

        @client.event(LoggedOutEv)
        def logged_out(_, event):
            self.connected = False
            self.linked_file.unlink(missing_ok=True)
            self.on_status("WhatsApp was unlinked from the phone")

        @client.event(MessageEv)
        def message(_, event):
            # Handled on another thread: the library must not be kept waiting.
            self.incoming.put(event)

        client.qr(lambda _, data: self.on_qr(data))

        self.client = client
        self.on_status("Connecting to WhatsApp...")

        try:
            client.connect()
        except Exception as error:
            self.logger.error("WhatsApp stopped: %s", error)
            self.on_status("WhatsApp could not connect. Check the internet connection.")
        finally:
            self.connected = False

    # -----------------------------------------

    def stop(self):

        if self.client is not None and self.thread.is_alive():
            self.client.stop()

    # -----------------------------------------

    def _handle_messages(self):

        while True:

            event = self.incoming.get()

            try:
                message = parse_message(event)
                if message is not None:
                    self.receive(message)
            except Exception:
                self.logger.exception("Could not handle a WhatsApp message")

    # -----------------------------------------

    def receive(self, message):

        if not message.from_me:

            message.sender = self._saved_name(message) or message.sender

            with self.lock:
                self.messages.append(message)

        reply, alert = self.busy.handle(message)

        if reply:

            error = None

            try:
                self._send(message.chat, reply)
            except ToolError as failure:
                error = str(failure)
                self.busy.reply_failed(message)

            self.on_auto_reply(message, reply, error)

        if alert and not message.from_me:
            self.on_message(message)

    # -----------------------------------------

    def _saved_name(self, message):

        if message.is_group or self.client is None:
            return None

        try:
            return self.client.contact.get_contact(message.chat).FullName
        except Exception:
            return None

    # -----------------------------------------

    def _require_connection(self):

        if not self.connected:
            raise ToolError(
                "WhatsApp is not connected. The user must press the WhatsApp button."
            )

    # -----------------------------------------

    def _send(self, jid, text):

        from neonize.proto.waE2E.WAWebProtobufsE2E_pb2 import Message

        self._require_connection()

        try:
            self.client.send_message(jid, Message(conversation=text))
        except Exception as error:
            raise ToolError(f"WhatsApp did not send the message: {error}") from error

    # -----------------------------------------

    def find_recipient(self, who):
        """Return (address, description) for a name or phone number."""

        self._require_connection()

        if re.fullmatch(r"\+?[\d\s()./-]{6,}", who.strip()):
            return self._by_phone(who, "")

        person = self.contacts.find(who, "phone")

        if person:
            return self._by_phone(f"+{person['phone']}", person["name"])

        people = {}

        for contact in self.client.contact.get_all_contacts():
            for name in {contact.Info.FullName, contact.Info.FirstName} - {""}:
                # The same person can be listed under a phone number and under
                # a hidden id. Prefer the number, as the user can recognise it.
                key = (contact.Info.FullName or name, name)
                if key not in people or contact.JID.Server == "s.whatsapp.net":
                    people[key] = {
                        "name": name,
                        "full": contact.Info.FullName or name,
                        "jid": contact.JID,
                    }

        found = {p["full"]: p["jid"] for p in match_name(who, list(people.values()))}

        if not found:
            # Someone who wrote recently but is not a saved contact.
            with self.lock:
                recent = [
                    {"name": m.sender, "jid": m.chat}
                    for m in self.messages if not m.is_group
                ]
            found = {
                f"{p['name']} (not in contacts)": p["jid"] for p in match_name(who, recent)
            }

        if not found:
            raise ToolError(f"I cannot find {who} on WhatsApp. Ask for the phone number.")

        if len(found) > 1:
            raise ToolError(
                f"Several people match {who}: {', '.join(found)}. Ask which one."
            )

        name, jid = next(iter(found.items()))
        number = f" +{jid.User}" if jid.Server == "s.whatsapp.net" else ""

        return jid, f"{name}{number}"

    # -----------------------------------------

    def _by_phone(self, phone, name):

        digits = clean_phone(phone, self.country_code)

        try:
            answers = self.client.is_on_whatsapp(f"+{digits}")
        except Exception as error:
            raise ToolError(f"WhatsApp could not check that number: {error}") from error

        for answer in answers:
            if answer.IsIn:
                return answer.JID, f"{name} +{digits}".strip()

        raise ToolError(f"+{digits} is not on WhatsApp.")

    # -----------------------------------------

    def send(self, jid, text):

        self._send(jid, text)

    # -----------------------------------------

    def new_messages(self, who=""):
        """Return the messages not reported yet, or everything from one person."""

        with self.lock:

            if who:
                found = [m for m in self.messages if who.casefold() in m.sender.casefold()]
            else:
                found = [m for m in self.messages if not m.seen]

            for message in found:
                message.seen = True

        if not found:
            self._require_connection()

        return found


def describe(messages):

    return "\n".join(
        f"{time.strftime('%d %b %H:%M', time.localtime(m.timestamp))} "
        f"{m.sender}{' (group)' if m.is_group else ''}: {m.text}"
        for m in messages
    )
