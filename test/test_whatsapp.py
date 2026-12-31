import time

import pytest

pytest.importorskip("neonize")

from neonize.proto import Neonize_pb2 as wa
from neonize.proto.waE2E import WAWebProtobufsE2E_pb2 as e2e

from ai.tools import ToolError
from ai.toolset import build_tools
from services.busy import BusyMode
from services.contacts import ContactBook
from services.webpage import WebSearch
from services.whatsapp import WhatsApp, parse_message


def jid(user, server="s.whatsapp.net"):
    return wa.JID(
        User=user, Server=server, RawAgent=0, Device=0, Integrator=0, IsEmpty=False
    )


def event(text="hello", user="111", server="s.whatsapp.net", from_me=False,
          message=None, timestamp=None):

    return wa.Message(
        Info=wa.MessageInfo(
            MessageSource=wa.MessageSource(
                Chat=jid(user, server), Sender=jid(user),
                IsFromMe=from_me, IsGroup=server == "g.us"
            ),
            Pushname=f"Person {user}",
            Timestamp=int(timestamp or time.time() + 1),
        ),
        Message=message or e2e.Message(conversation=text),
    )


class FakeClient:

    def __init__(self):
        self.sent = []
        self.contact = self
        self.contacts = ()
        self.fails = False

    def send_message(self, to, message):
        if self.fails:
            raise RuntimeError("offline")
        self.sent.append((to.User, message.conversation))

    def get_contact(self, user):
        return wa.ContactInfo(FullName="")

    def get_all_contacts(self):
        return [
            wa.Contact(JID=jid(user, server), Info=wa.ContactInfo(
                FullName=name, FirstName=name.split()[0]
            ))
            for name, user, server in self.contacts
        ]

    def is_on_whatsapp(self, number):
        user = number.lstrip("+")
        return [wa.IsOnWhatsAppResponse(Query=number, JID=jid(user), IsIn=user != "88000000")]


@pytest.fixture
def app(tmp_path):

    app = WhatsApp(
        tmp_path / "wa.db", ContactBook(tmp_path / "c.json"), BusyMode("Naim")
    )
    app.client = FakeClient()
    app.connected = True
    app.alerts = []
    app.on_message = lambda message: app.alerts.append(message.text)
    app.receive_event = lambda *a, **k: app.receive(parse_message(event(*a, **k)))

    return app


def test_parse():

    message = parse_message(event("hi", timestamp=1_800_000_000_000))
    photo = e2e.Message(imageMessage=e2e.ImageMessage(caption="look"))
    reaction = e2e.Message(reactionMessage=e2e.ReactionMessage(text="+"))

    assert (message.text, message.sender) == ("hi", "Person 111")
    assert message.timestamp == 1_800_000_000
    assert parse_message(event(message=photo)).text == "[photo] look"
    assert parse_message(event(user="status", server="broadcast")) is None
    assert parse_message(event(message=reaction)) is None


def test_normal_mode_alerts_and_never_replies(app):

    app.receive_event("hi")
    app.receive_event("group talk", server="g.us")

    assert app.alerts == ["hi"]
    assert app.client.sent == []


def test_busy_mode_replies_once_per_person(app):

    app.busy.start("in a meeting until 5.")
    app.receive_event("hi")
    app.receive_event("are you there?")
    app.receive_event("hey", user="222")

    assert [user for user, _ in app.client.sent] == ["111", "222"]
    assert "Naim is busy right now (in a meeting until 5)" in app.client.sent[0][1]
    assert app.alerts == []
    assert [m.text for m in app.busy.stop()] == ["hi", "are you there?", "hey"]


def test_busy_mode_lets_urgent_messages_through(app):

    app.busy.start()
    app.receive_event("hi")
    app.receive_event("This is URGENT!")

    assert app.alerts == ["This is URGENT!"]
    assert len(app.client.sent) == 1


def test_busy_mode_does_not_answer_groups_old_messages_or_own_chats(app):

    app.busy.start()
    app.receive_event("group", server="g.us")
    app.receive_event("yesterday", user="222", timestamp=time.time() - 86400)
    app.receive_event("I wrote this myself", user="333", from_me=True)
    app.receive_event("their answer", user="333")

    assert app.client.sent == []


def test_failed_auto_reply_is_reported_and_tried_again(app):

    errors = []
    app.on_auto_reply = lambda message, reply, error: errors.append(error)
    app.busy.start()
    app.client.fails = True
    app.receive_event("one")
    app.client.fails = False
    app.receive_event("two")

    assert "offline" in errors[0] and errors[1] is None
    assert len(app.client.sent) == 1


def test_find_recipient(app):

    app.client.contacts = [
        ("Ammu", "8801", "s.whatsapp.net"), ("Ammu", "999", "lid"),
        ("Rahim Khan", "8802", "s.whatsapp.net"), ("Rahim Uddin", "8803", "s.whatsapp.net"),
    ]
    app.contacts.save("Karim", phone="+88055555")

    assert app.find_recipient("ammu")[1] == "Ammu +8801"
    assert app.find_recipient("Karim")[1] == "Karim +88055555"
    assert app.find_recipient("+880 1712 345678")[1] == "+8801712345678"

    for wrong in ("Rahim", "Nobody", "+88000000"):
        with pytest.raises(ToolError):
            app.find_recipient(wrong)

    app.receive_event("hi", user="444")
    assert app.find_recipient("Person 444")[1] == "Person 444 (not in contacts) +444"


def test_messages_are_reported_once(app):

    app.receive_event("hi")

    assert [m.text for m in app.new_messages()] == ["hi"]
    assert app.new_messages() == []
    assert [m.text for m in app.new_messages("person 111")] == ["hi"]


def test_tools(app):

    tools = {
        tool.name: tool for tool in
        build_tools(None, app, app.contacts, app.busy, None, WebSearch())
    }
    action = tools["send_whatsapp"].run(to="+88055555", message="Hello")

    assert app.client.sent == []        # nothing happens before approval
    assert "+88055555" in action.details and "Hello" in action.details
    action.execute()
    assert app.client.sent == [("88055555", "Hello")]

    app.connected = False
    assert "WARNING" in tools["start_busy_mode"].run().execute()
    assert tools["run_command"].run(command="ls").voice_ok is False
