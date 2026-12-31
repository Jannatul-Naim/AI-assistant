# Jarvis – AI Desktop Assistant

A desktop assistant you can talk to. Say **"Hey Jarvis"** and it answers, searches
the web, sends mail, handles WhatsApp and controls your computer. The AI model runs
on your own computer with [Ollama](https://ollama.com).

## What you can say

| Say | What happens |
|---|---|
| "Is the RTX 5070 available in Dhaka?" | Searches the web and tells you the answer |
| "Send a mail to Rahim that I will be late" | Writes it, shows it, sends it after your yes |
| "Any new mail?" / "Check my WhatsApp" | Reads you what is new |
| "Tell Ammu on WhatsApp I am on my way" | Sends it after your yes |
| "I am busy, in a meeting until 5" | Answers WhatsApp for you and stays quiet |
| "I am free again" | Tells you who wrote |
| "Remind me in 20 minutes to call Karim" | Reminds you, even after a restart |
| "Open Facebook" / "Open Firefox" | Opens it |
| "Save Rahim's email, it is ..." | Remembers it for next time |

## Setup

You need Python 3.12 with Tkinter, and Ollama. Use a computer with a microphone.

**1. Get the code and create an environment**

```bash
git clone https://github.com/Jannatul-Naim/AI-assistant
cd AI-assistant
conda create -n ai python=3.12
conda activate ai
```

**2. On Ubuntu only, install the system packages**

```bash
sudo apt install portaudio19-dev python3-tk libmagic1
```

**3. Install the Python packages** (both commands)

```bash
python -m pip install -r requirements.txt
```

```bash
python -m pip install --no-deps openwakeword==0.6.0
```

**4. Get an AI model that can use tools**

```bash
ollama pull qwen2.5:7b
```

`llama3:8b` can only chat. It cannot send, search or open anything.

**5. Add your settings**

Copy `.env.example` to `.env` and fill it in. For Gmail, turn on 2-step verification
and create an [app password](https://myaccount.google.com/apppasswords); your normal
password does not work. Never share `.env` or commit it.

**6. Start it**

```bash
python main.py
```

**7. Link WhatsApp**

Press **WhatsApp** and scan the code with your phone: Settings > Linked devices >
Link a device.

## Please know

* **WhatsApp:** there is no official way for apps to use a personal account. This uses
  the unofficial `neonize` library, and WhatsApp can restrict or ban accounts for that.
  Consider trying it with a second number first. It sees only messages that arrive
  while the app is linked, not your old chats.
* **Facebook:** Jarvis can open it, but cannot read or answer Messenger. Facebook offers
  that only for Pages.
* **It must be running:** when the computer is off or asleep, nobody gets a reply.
* **What leaves your computer:** what you say after "Hey Jarvis" goes to Google to become
  text. What Jarvis says out loud goes to Microsoft to become speech, including mail it
  reads to you. Searches go to search engines. The AI model and the listening for
  "Hey Jarvis" stay on your computer.

## Safety

* Sending mail or WhatsApp messages always needs your yes, spoken or clicked. You see
  the real address and the full text first.
* Commands on your computer always need a click.
* After Jarvis has read a mail, message, file or web page, everything else that acts
  needs your yes too, because such text can try to trick an AI.
* Busy mode sends one fixed text per person, never to groups. Someone who answers with
  URGENT is announced to you. If you write to a person yourself, Jarvis stays out of it.

## Project structure

```text
main.py               Starts everything
config.py             Settings (personal ones come from .env)
ai/assistant.py       The conversation loop
ai/tools.py           How tools run, and when approval is needed
ai/toolset.py         The list of things Jarvis can do. Add new ones here
ai/ollama_client.py   Connection to the AI model
ai/memory.py          Conversation memory
services/             Email, WhatsApp, busy mode, web, contacts, reminders, computer
speech/               Wake word, speech to text, text to speech
ui/app.py             The window
test/                 Tests
```

`data/`, `memory/`, `logs/` and `.env` are private and are not committed to git.

## Tests

```bash
python -m pytest
```

## Author

Naim. AI / Machine Learning / Computer Science project, for personal and educational use.
