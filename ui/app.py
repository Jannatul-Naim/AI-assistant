"""
ui/app.py

Main GUI for AI Assistant.
"""

import tkinter as tk
from tkinter import ttk
from tkinter.scrolledtext import ScrolledText
import threading
import datetime


class AssistantGUI:

    def __init__(self, debug=False):

        self.debug = debug

        self.root = tk.Tk()

        self.root.title("AI Desktop Assistant")

        self.root.geometry("950x700")

        self.root.minsize(850, 600)

        self.root.configure(bg="#202124")

        self.current_model = tk.StringVar(value="llama3:8b")

        self.status_text = tk.StringVar(value="Ready")

        self.create_widgets()

    # --------------------------------------------------

    def log(self, message):

        if self.debug:
            print(f"[GUI] {message}")

    # --------------------------------------------------

    def create_widgets(self):

        title = tk.Label(
            self.root,
            text="AI Desktop Assistant",
            bg="#202124",
            fg="white",
            font=("Segoe UI", 20, "bold")
        )

        title.pack(pady=10)

        # -----------------------------

        top_frame = tk.Frame(
            self.root,
            bg="#202124"
        )

        top_frame.pack(fill="x", padx=15)

        tk.Label(
            top_frame,
            text="Model:",
            bg="#202124",
            fg="white",
            font=("Segoe UI", 11)
        ).pack(side="left")

        model_box = ttk.Combobox(
            top_frame,
            width=25,
            state="readonly",
            textvariable=self.current_model
        )

        model_box["values"] = (
            "llama3:8b",
            "gpt-oss:120b-cloud"
        )

        model_box.pack(side="left", padx=10)

        # -----------------------------

        self.chat = ScrolledText(
            self.root,
            wrap=tk.WORD,
            font=("Consolas", 11),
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

        self.chat.insert(
            tk.END,
            "Assistant started.\n\n"
        )

        self.chat.configure(state="disabled")

        # -----------------------------

        bottom = tk.Frame(
            self.root,
            bg="#202124"
        )

        bottom.pack(fill="x", padx=15, pady=10)

        self.user_input = tk.Entry(
            bottom,
            font=("Segoe UI", 12)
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

        send_btn = tk.Button(
            bottom,
            text="Send",
            width=10,
            command=self.send_message
        )

        send_btn.pack(side="left")

        voice_btn = tk.Button(
            bottom,
            text="🎤 Voice",
            width=10,
            command=self.voice_input
        )

        voice_btn.pack(side="left", padx=5)

        stop_btn = tk.Button(
            bottom,
            text="Stop",
            width=10,
            command=self.stop_speaking
        )

        stop_btn.pack(side="left")

        # -----------------------------

        status = tk.Label(
            self.root,
            textvariable=self.status_text,
            anchor="w",
            bg="#2D2D2D",
            fg="white"
        )

        status.pack(fill="x")

    # --------------------------------------------------

    def append_chat(self, speaker, message):

        timestamp = datetime.datetime.now().strftime("%H:%M:%S")

        self.chat.configure(state="normal")

        self.chat.insert(
            tk.END,
            f"[{timestamp}] {speaker}: {message}\n\n"
        )

        self.chat.configure(state="disabled")

        self.chat.see(tk.END)

    # --------------------------------------------------

    def send_message(self, event=None):

        text = self.user_input.get().strip()

        if not text:
            return

        self.user_input.delete(0, tk.END)

        self.append_chat("You", text)

        thread = threading.Thread(
            target=self.process_ai,
            args=(text,),
            daemon=True
        )

        thread.start()

    # --------------------------------------------------

    def process_ai(self, prompt):

        self.status_text.set("Thinking...")

        self.log("Sending prompt to AI...")

        try:

            # Later we'll replace this
            # with ai.ollama_client

            response = (
                f"(Demo Response)\n\n"
                f"Current Model: {self.current_model.get()}\n\n"
                f"You said:\n{prompt}"
            )

        except Exception as e:

            response = str(e)

        self.root.after(
            0,
            lambda: self.finish_response(response)
        )

    # --------------------------------------------------

    def finish_response(self, response):

        self.append_chat("Assistant", response)

        self.status_text.set("Ready")

    # --------------------------------------------------

    def voice_input(self):

        self.append_chat(
            "System",
            "Voice input module not added yet."
        )

    # --------------------------------------------------

    def stop_speaking(self):

        self.append_chat(
            "System",
            "Speech engine not added yet."
        )

    # --------------------------------------------------

    def run(self):

        self.root.mainloop()