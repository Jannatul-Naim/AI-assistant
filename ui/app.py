"""
Main GUI for AI Desktop Assistant
"""

import threading
import tkinter as tk

from tkinter import ttk
from tkinter.scrolledtext import ScrolledText

import datetime

from config import (
    DEFAULT_MODEL,
    STT_TIMEOUT,
    STT_PHRASE_TIME_LIMIT
)


class AssistantGUI:

    def __init__(
        self,
        assistant,
        stt,
        tts,
        debug=False
    ):

        self.assistant = assistant

        self.stt = stt

        self.tts = tts

        self.debug = debug

        self.root = tk.Tk()

        self.root.title(
            "AI Desktop Assistant"
        )

        self.root.geometry(
            "950x700"
        )

        self.root.minsize(
            850,
            600
        )

        self.root.configure(
            bg="#202124"
        )

        self.current_model = (
            tk.StringVar(
                value=DEFAULT_MODEL
            )
        )

        self.status_text = (
            tk.StringVar(
                value="Ready"
            )
        )

        self.is_processing = False

        self.create_widgets()

        self.load_models()

        self.root.protocol(
            "WM_DELETE_WINDOW",
            self.on_close
        )

    # -----------------------------------------

    def log(self, message):

        if self.debug:
            print(
                f"[GUI] {message}"
            )

    # -----------------------------------------

    def ui(self, function, *args):

        """
        Safely execute GUI updates
        from any thread.
        """

        self.root.after(
            0,
            function,
            *args
        )

    # -----------------------------------------

    def create_widgets(self):

        title = tk.Label(
            self.root,
            text="AI Desktop Assistant",
            bg="#202124",
            fg="white",
            font=(
                "Segoe UI",
                20,
                "bold"
            )
        )

        title.pack(
            pady=10
        )

        # -------------------------

        top_frame = tk.Frame(
            self.root,
            bg="#202124"
        )

        top_frame.pack(
            fill="x",
            padx=15
        )

        tk.Label(
            top_frame,
            text="Model:",
            bg="#202124",
            fg="white"
        ).pack(
            side="left"
        )

        self.model_box = ttk.Combobox(
            top_frame,
            width=30,
            state="readonly",
            textvariable=self.current_model
        )

        self.model_box.pack(
            side="left",
            padx=10
        )

        refresh_button = tk.Button(
            top_frame,
            text="Refresh Models",
            command=self.load_models
        )

        refresh_button.pack(
            side="left"
        )

        # -------------------------

        clear_button = tk.Button(
            top_frame,
            text="Clear Memory",
            command=self.clear_memory
        )

        clear_button.pack(
            side="right"
        )

        # -------------------------

        self.chat = ScrolledText(
            self.root,
            wrap=tk.WORD,
            font=(
                "Consolas",
                11
            ),
            bg="#111111",
            fg="#00FFAA",
            insertbackground="white"
        )

        self.chat.pack(
            fill="both",
            expand=True,
            padx=15,
            pady=10
        )

        self.append_chat(
            "System",
            "Assistant started."
        )

        self.chat.configure(
            state="disabled"
        )

        # -------------------------

        bottom = tk.Frame(
            self.root,
            bg="#202124"
        )

        bottom.pack(
            fill="x",
            padx=15,
            pady=10
        )

        self.user_input = tk.Entry(
            bottom,
            font=(
                "Segoe UI",
                12
            )
        )

        self.user_input.pack(
            side="left",
            fill="x",
            expand=True,
            padx=(0, 8)
        )

        self.user_input.bind(
            "<Return>",
            self.send_message
        )

        self.send_button = tk.Button(
            bottom,
            text="Send",
            width=10,
            command=self.send_message
        )

        self.send_button.pack(
            side="left"
        )

        self.voice_button = tk.Button(
            bottom,
            text="🎤 Voice",
            width=10,
            command=self.voice_input
        )

        self.voice_button.pack(
            side="left",
            padx=5
        )

        self.stop_button = tk.Button(
            bottom,
            text="Stop",
            width=10,
            command=self.stop_speaking
        )

        self.stop_button.pack(
            side="left"
        )

        # -------------------------

        status = tk.Label(
            self.root,
            textvariable=self.status_text,
            anchor="w",
            bg="#2D2D2D",
            fg="white"
        )

        status.pack(
            fill="x"
        )

    # -----------------------------------------

    def append_chat(
        self,
        speaker,
        message
    ):

        timestamp = (
            datetime.datetime.now()
            .strftime("%H:%M:%S")
        )

        self.chat.configure(
            state="normal"
        )

        self.chat.insert(
            tk.END,
            f"[{timestamp}] "
            f"{speaker}: "
            f"{message}\n\n"
        )

        self.chat.configure(
            state="disabled"
        )

        self.chat.see(
            tk.END
        )

    # -----------------------------------------

    def set_status(self, text):

        self.status_text.set(text)

    # -----------------------------------------

    def set_processing(self, value):

        self.is_processing = value

        state = (
            "disabled"
            if value
            else "normal"
        )

        self.send_button.configure(
            state=state
        )

        self.voice_button.configure(
            state=state
        )

    # -----------------------------------------

    def load_models(self):

        threading.Thread(
            target=self._load_models_thread,
            daemon=True
        ).start()

    # -----------------------------------------

    def _load_models_thread(self):

        models = (
            self.assistant.get_models()
        )

        if not models:

            models = [
                DEFAULT_MODEL
            ]

        self.ui(
            self._update_models,
            models
        )

    # -----------------------------------------

    def _update_models(
        self,
        models
    ):

        self.model_box[
            "values"
        ] = models

        if (
            self.current_model.get()
            not in models
        ):

            self.current_model.set(
                models[0]
            )

    # -----------------------------------------

    def send_message(
        self,
        event=None
    ):

        if self.is_processing:
            return

        text = (
            self.user_input.get()
            .strip()
        )

        if not text:
            return

        self.user_input.delete(
            0,
            tk.END
        )

        model = (
            self.current_model.get()
        )

        self.append_chat(
            "You",
            text
        )

        self.set_processing(
            True
        )

        self.set_status(
            "Thinking..."
        )

        threading.Thread(
            target=self.process_ai,
            args=(text, model),
            daemon=True
        ).start()

    # -----------------------------------------

    def process_ai(
        self,
        text,
        model
    ):

        response = (
            self.assistant.ask(
                text,
                model=model
            )
        )

        self.ui(
            self.finish_response,
            response
        )

    # -----------------------------------------

    def finish_response(
        self,
        response
    ):

        self.append_chat(
            "Assistant",
            response
        )

        self.set_status(
            "Ready"
        )

        self.set_processing(
            False
        )

        # Speak in background

        self.tts.speak(
            response
        )

    # -----------------------------------------

    def voice_input(self):

        if self.is_processing:
            return

        self.set_processing(
            True
        )

        self.set_status(
            "Listening..."
        )

        threading.Thread(
            target=self._voice_thread,
            daemon=True
        ).start()

    # -----------------------------------------

    def _voice_thread(self):

        text = self.stt.listen(
            timeout=STT_TIMEOUT,
            phrase_time_limit=STT_PHRASE_TIME_LIMIT
        )

        if not text:

            self.ui(
                self.voice_failed
            )

            return

        model = (
            self.current_model.get()
        )

        self.ui(
            self.append_chat,
            "You",
            text
        )

        self.ui(
            self.set_status,
            "Thinking..."
        )

        response = (
            self.assistant.ask(
                text,
                model=model
            )
        )

        self.ui(
            self.finish_response,
            response
        )

    # -----------------------------------------

    def voice_failed(self):

        self.append_chat(
            "System",
            "No speech recognized."
        )

        self.set_status(
            "Ready"
        )

        self.set_processing(
            False
        )

    # -----------------------------------------

    def stop_speaking(self):

        self.tts.stop()

        self.append_chat(
            "System",
            "Speech stopped."
        )

    # -----------------------------------------

    def clear_memory(self):

        self.assistant.clear_memory()

        self.append_chat(
            "System",
            "Conversation memory cleared."
        )

    # -----------------------------------------

    def on_close(self):

        self.tts.shutdown()

        self.root.destroy()

    # -----------------------------------------

    def run(self):

        self.root.mainloop()