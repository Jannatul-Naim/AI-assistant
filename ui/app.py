"""
Main GUI for AI Desktop Assistant
"""

import base64
import datetime
import io
import queue
import re
import threading
import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText

from ai.ollama_client import OllamaError
from config import DEFAULT_MODEL, HANDS_FREE, STT_PHRASE_TIME_LIMIT, STT_TIMEOUT
from services.whatsapp import describe
from utils.logger import get_logger


BACKGROUND = "#202124"

APPROVAL_SECONDS = 120

YES = {"yes", "yeah", "yep", "sure", "ok", "okay", "confirm", "send", "go"}
NO = {"no", "nope", "not", "don't", "dont", "never", "cancel", "stop", "wait"}


def spoken_answer(text):
    """True for yes, False for no, None when it is not clear."""

    words = set(re.findall(r"[a-z']+", (text or "").lower().replace("’", "'")))

    if words & NO:
        return False

    return True if words & YES else None


class AssistantGUI:

    def __init__(
        self, assistant, stt, tts, wake, whatsapp, busy, reminders, debug=False
    ):

        self.assistant = assistant
        self.stt = stt
        self.tts = tts
        self.wake = wake
        self.whatsapp = whatsapp
        self.busy = busy
        self.reminders = reminders
        self.debug = debug
        self.logger = get_logger("GUI")

        self.root = tk.Tk()
        self.root.title("Jarvis")
        self.root.geometry("950x700")
        self.root.minsize(850, 600)
        self.root.configure(bg=BACKGROUND)

        self.current_model = tk.StringVar(value=DEFAULT_MODEL)
        self.status_text = tk.StringVar(value="Ready")
        self.hands_free = tk.BooleanVar(value=HANDS_FREE)

        self.is_processing = False
        self.ui_queue = queue.Queue()
        self.pending_approval = None
        self.qr_window = None
        self.closing = False

        self.create_widgets()
        self.connect_services()
        self.load_models()

        self.root.protocol("WM_DELETE_WINDOW", self.on_close)
        self.root.after(0, self._run_ui_queue)

    # -----------------------------------------
    # Threads
    # -----------------------------------------

    def ui(self, function, *args):
        """Run a function on the GUI thread. Safe to call from any thread."""

        self.ui_queue.put((function, args))

    def _run_ui_queue(self):

        while not self.closing:

            try:
                function, args = self.ui_queue.get_nowait()
            except queue.Empty:
                break

            try:
                function(*args)
            except Exception:
                self.logger.exception("GUI update failed")

        if not self.closing:
            self.busy_button.configure(
                text="Busy: ON" if self.busy.active else "Busy: off",
                bg="#B3261E" if self.busy.active else "#3C4043"
            )
            self.root.after(50, self._run_ui_queue)

    # -----------------------------------------
    # Layout
    # -----------------------------------------

    def _button(self, parent, text, command, **options):

        return tk.Button(
            parent, text=text, command=command,
            bg="#3C4043", fg="white", activebackground="#5F6368",
            activeforeground="white", relief="flat", padx=10, **options
        )

    def create_widgets(self):

        tk.Label(
            self.root, text="Jarvis", bg=BACKGROUND, fg="white",
            font=("Segoe UI", 20, "bold")
        ).pack(pady=10)

        top = tk.Frame(self.root, bg=BACKGROUND)
        top.pack(fill="x", padx=15)

        tk.Label(top, text="Model:", bg=BACKGROUND, fg="white").pack(side="left")

        self.model_box = ttk.Combobox(
            top, width=22, state="readonly", textvariable=self.current_model
        )
        self.model_box.pack(side="left", padx=10)

        self._button(top, "Refresh", self.load_models).pack(side="left")

        tk.Checkbutton(
            top, text='Listen for "Hey Jarvis"', variable=self.hands_free,
            command=self.toggle_hands_free, bg=BACKGROUND, fg="white",
            selectcolor="#3C4043", activebackground=BACKGROUND, activeforeground="white"
        ).pack(side="left", padx=10)

        self._button(top, "Clear Memory", self.clear_memory).pack(side="right")

        self.busy_button = self._button(top, "Busy: off", self.toggle_busy, width=8)
        self.busy_button.pack(side="right", padx=5)

        self._button(top, "WhatsApp", self.whatsapp.connect).pack(side="right")

        # The bottom parts are packed before the chat, so the chat is what
        # shrinks when the window is small or an approval is showing.

        tk.Label(
            self.root, textvariable=self.status_text, anchor="w", bg="#2D2D2D", fg="white"
        ).pack(side="bottom", fill="x")

        bottom = tk.Frame(self.root, bg=BACKGROUND)
        bottom.pack(side="bottom", fill="x", padx=15, pady=10)

        self.stop_button = self._button(bottom, "Stop", self.stop_speaking, width=8)
        self.stop_button.pack(side="right")

        self.voice_button = self._button(bottom, "🎤 Voice", self.voice_input, width=8)
        self.voice_button.pack(side="right", padx=5)

        self.send_button = self._button(bottom, "Send", self.send_message, width=8)
        self.send_button.pack(side="right")

        self.user_input = tk.Entry(bottom, font=("Segoe UI", 12))
        self.user_input.pack(side="left", fill="x", expand=True, padx=(0, 8))
        self.user_input.bind("<Return>", self.send_message)
        self.user_input.focus_set()

        self.approval_frame = tk.Frame(self.root, bg="#3A2F12", padx=12, pady=10)
        self.approval_title = tk.Label(
            self.approval_frame, bg="#3A2F12", fg="#FDD663", anchor="w",
            font=("Segoe UI", 12, "bold")
        )
        self.approval_title.pack(fill="x")

        self.approval_text = ScrolledText(
            self.approval_frame, height=7, wrap=tk.WORD, bg="#2A220D", fg="white",
            font=("Segoe UI", 11), relief="flat", state="disabled"
        )
        self.approval_text.pack(fill="x", pady=6)

        self._button(
            self.approval_frame, "Yes, do it", lambda: self.decide(True)
        ).pack(side="right")
        self._button(
            self.approval_frame, "No", lambda: self.decide(False)
        ).pack(side="right", padx=6)

        self.chat = ScrolledText(
            self.root, wrap=tk.WORD, font=("Consolas", 11), bg="#111111",
            fg="#00FFAA", insertbackground="white", state="disabled"
        )
        self.chat.pack(fill="both", expand=True, padx=15, pady=10)

        self.append_chat("System", "Assistant started.")

    # -----------------------------------------

    def append_chat(self, speaker, message):

        timestamp = datetime.datetime.now().strftime("%H:%M:%S")

        self.chat.configure(state="normal")
        self.chat.insert(tk.END, f"[{timestamp}] {speaker}: {message}\n\n")
        self.chat.configure(state="disabled")
        self.chat.see(tk.END)

    # -----------------------------------------

    def set_status(self, text):

        self.status_text.set(text)

    # -----------------------------------------

    def set_processing(self, value):

        self.is_processing = value
        state = "disabled" if value else "normal"
        self.send_button.configure(state=state)
        self.voice_button.configure(state=state)

    # -----------------------------------------
    # Services
    # -----------------------------------------

    def connect_services(self):

        self.whatsapp.on_status = lambda text: self.ui(self.whatsapp_status, text)
        self.whatsapp.on_qr = lambda data: self.ui(self.show_qr, data)
        self.whatsapp.on_message = lambda message: self.ui(self.whatsapp_message, message)
        self.whatsapp.on_auto_reply = (
            lambda message, reply, error: self.ui(self.auto_replied, message, error)
        )
        self.reminders.on_due = lambda text: self.ui(self.reminder_due, text)
        self.wake.on_wake = lambda: self.ui(self.wake_up)
        self.wake.on_error = lambda text: self.ui(self.wake_failed, text)

        if not self.tts.available:
            self.append_chat("System", "No speakers found, so I will answer in text only.")

        if self.whatsapp.is_linked:
            self.whatsapp.connect()

        if self.hands_free.get():
            self.wake.resume()

    # -----------------------------------------

    def whatsapp_status(self, text):

        self.append_chat("System", text)

        if self.whatsapp.connected:
            self.close_qr()

    # -----------------------------------------

    def show_qr(self, data):
        """Show a login code. WhatsApp replaces it every few seconds."""

        import segno

        image = io.BytesIO()
        segno.make_qr(data).save(image, kind="png", scale=6, border=4)
        self.qr_image = tk.PhotoImage(data=base64.b64encode(image.getvalue()))

        if self.qr_window is None:

            self.qr_window = tk.Toplevel(self.root)
            self.qr_window.title("Link WhatsApp")
            self.qr_window.protocol("WM_DELETE_WINDOW", self.close_qr)

            tk.Label(
                self.qr_window, padx=15, pady=10, text=(
                    "On your phone: WhatsApp > Settings > Linked devices > "
                    "Link a device, then scan this."
                )
            ).pack()

            self.qr_label = tk.Label(self.qr_window)
            self.qr_label.pack(padx=15, pady=15)

        self.qr_label.configure(image=self.qr_image)

    def close_qr(self):

        if self.qr_window is not None:
            self.qr_window.destroy()
            self.qr_window = None

    # -----------------------------------------

    def whatsapp_message(self, message):

        self.append_chat("WhatsApp", f"{message.sender}: {message.text}")

        kind = "Urgent" if self.busy.active else "New"
        self.announce(f"{kind} WhatsApp message from {message.sender}.")

    # -----------------------------------------

    def auto_replied(self, message, error):

        self.append_chat(
            "Busy mode",
            f"I could not answer {message.sender}: {error}" if error
            else f"I told {message.sender} that you are busy."
        )

    # -----------------------------------------

    def reminder_due(self, text):

        self.append_chat("Reminder", text)
        self.announce(f"Reminder: {text}")

    # -----------------------------------------

    def announce(self, text):
        """Say something unasked, unless that would talk over a conversation."""

        if not self.is_processing and not self.tts.is_speaking:
            self.tts.speak(text)

    # -----------------------------------------

    def toggle_busy(self):

        if self.busy.active:

            missed = self.busy.stop()

            for message in missed:
                message.seen = True

            self.append_chat(
                "System",
                "Busy mode is off. " + (
                    f"Messages received:\n{describe(missed)}" if missed
                    else "Nobody wrote."
                )
            )
            return

        reply = self.busy.start()

        self.append_chat(
            "System", f"Busy mode is on. People who write on WhatsApp get:\n{reply}"
        )

        if not self.whatsapp.connected:
            self.append_chat(
                "System",
                "WhatsApp is not connected, so nobody gets a reply yet. "
                "Press the WhatsApp button."
            )

    # -----------------------------------------
    # Models
    # -----------------------------------------

    def load_models(self):

        threading.Thread(target=self._load_models_thread, daemon=True).start()

    def _load_models_thread(self):

        self.ui(self._update_models, self.assistant.get_models() or [DEFAULT_MODEL])

    def _update_models(self, models):

        self.model_box["values"] = models

        if self.current_model.get() not in models:
            self.current_model.set(models[0])

    # -----------------------------------------
    # Conversation
    # -----------------------------------------

    def send_message(self, event=None):

        text = self.user_input.get().strip()

        if self.is_processing or not text:
            return

        self.user_input.delete(0, tk.END)
        self.append_chat("You", text)
        self._start_turn(self._text_turn, text, self.current_model.get())

    # -----------------------------------------

    def voice_input(self):

        if self.is_processing:
            return

        self.tts.stop()
        self._start_turn(self._voice_turn, self.current_model.get())

    # -----------------------------------------

    def wake_up(self):

        if self.is_processing:
            return      # listening continues when the current turn ends

        self.root.bell()
        self.voice_input()

    # -----------------------------------------

    def _start_turn(self, turn, *args):

        self.set_processing(True)

        threading.Thread(target=self._run_turn, args=(turn, args), daemon=True).start()

    def _run_turn(self, turn, args):
        """Whatever goes wrong, the window must become usable again."""

        try:
            turn(*args)
        except OllamaError as error:
            self.ui(self.append_chat, "System", str(error))
        except Exception as error:
            self.logger.exception("The request failed")
            self.ui(self.append_chat, "System", f"Something went wrong: {error}")
        finally:
            self.ui(self._end_turn)

    def _end_turn(self):

        self.set_status("Ready")
        self.set_processing(False)
        self._resume_wake()

    # -----------------------------------------

    def _text_turn(self, text, model):

        self._answer(text, model, by_voice=False)

    # -----------------------------------------

    def _voice_turn(self, model):

        self.wake.pause()

        while True:

            self.ui(self.set_status, "Listening...")

            text = self.stt.listen(
                timeout=STT_TIMEOUT, phrase_time_limit=STT_PHRASE_TIME_LIMIT
            )

            if not text:
                self.ui(self.append_chat, "System", "No speech recognized.")
                return

            self.ui(self.append_chat, "You", text)

            response = self._answer(text, model, by_voice=True)

            if not response.endswith("?"):
                return

            # The assistant asked something, so listen for the answer.
            self.tts.wait()

    # -----------------------------------------

    def _answer(self, text, model, by_voice):

        self.ui(self.set_status, "Thinking...")

        response = self.assistant.ask(
            text,
            model=model,
            approve=lambda action: self.approve(action, by_voice),
            notify=lambda note: self.ui(self.append_chat, "System", note)
        )

        self.ui(self.append_chat, "Jarvis", response)
        self.tts.speak(response)

        return response

    # -----------------------------------------
    # Approval
    # -----------------------------------------

    def approve(self, action, by_voice):
        """Ask the user about an action. Called from the worker thread."""

        approval = {"decided": threading.Event(), "answer": False}
        decided = approval["decided"]

        self.ui(self._show_approval, action, approval)

        if by_voice and action.voice_ok:
            self._ask_by_voice(action, approval)

        if not decided.wait(APPROVAL_SECONDS):
            self.ui(self.append_chat, "System", "No answer, so I did not do it.")

        self.ui(self._hide_approval)

        return approval["answer"]

    # -----------------------------------------

    def _ask_by_voice(self, action, approval):

        question = f"{action.title}. {action.details}. Should I do it?"

        for _ in range(2):

            self.tts.speak(question)
            self.tts.wait()

            if approval["decided"].is_set():
                return

            answer = spoken_answer(self.stt.listen(timeout=6, phrase_time_limit=4))

            if approval["decided"].is_set():
                return

            if answer is not None:
                self._decide(approval, answer)
                return

            question = "Please say yes or no."

    # -----------------------------------------

    def _show_approval(self, action, approval):

        self.pending_approval = approval
        self.set_status("Waiting for your answer...")

        self.approval_title.configure(text=action.title)
        self.approval_text.configure(state="normal")
        self.approval_text.delete("1.0", tk.END)
        self.approval_text.insert("1.0", action.details)
        self.approval_text.configure(state="disabled")
        self.approval_frame.pack(side="bottom", fill="x", padx=15, before=self.chat)

        if not self.is_visible():
            self.root.bell()

    def _hide_approval(self):

        self.pending_approval = None
        self.approval_frame.pack_forget()
        self.set_status("Thinking...")

    def is_visible(self):

        return self.root.focus_displayof() is not None

    # -----------------------------------------

    def decide(self, answer):

        if self.pending_approval is not None:
            self._decide(self.pending_approval, answer)
            self.tts.stop()

    @staticmethod
    def _decide(approval, answer):

        approval["answer"] = answer
        approval["decided"].set()

    # -----------------------------------------
    # Hands-free
    # -----------------------------------------

    def toggle_hands_free(self):

        if self.hands_free.get():
            if not self.is_processing:
                self.wake.resume()
        else:
            self.wake.listening.clear()

    def _resume_wake(self):

        if self.hands_free.get():
            self.wake.resume()

    def wake_failed(self, text):

        self.hands_free.set(False)
        self.append_chat("System", text)

    # -----------------------------------------

    def stop_speaking(self):

        self.tts.stop()

    # -----------------------------------------

    def clear_memory(self):

        self.append_chat("System", self.assistant.clear_memory())

    # -----------------------------------------

    def on_close(self):

        self.closing = True
        self.decide(False)
        self.wake.listening.clear()
        self.reminders.stop()
        self.whatsapp.stop()
        self.tts.shutdown()
        self.root.destroy()

    # -----------------------------------------

    def run(self):

        self.reminders.start()
        self.root.mainloop()
