import threading
import tkinter as tk
import customtkinter as ctk
import ollama
import speech_recognition as sr
import pyttsx3

# Initialize modern GUI theme
ctk.set_appearance_mode("Dark")
ctk.set_default_color_theme("blue")

class VoiceAIAssistant(ctk.CTk):
    def __init__(self):
        super().__init__()
        
        self.title("Voice AI Assistant")
        self.geometry("500x420")
        self.resizable(False, False)
        
        self.is_listening = False
        
        # UI Elements
        self.label_title = ctk.CTkLabel(self, text="Voice AI Assistant", font=ctk.CTkFont(size=24, weight="bold"))
        self.label_title.pack(pady=20)
        
        # Model Selection Dropdown
        self.label_model = ctk.CTkLabel(self, text="Choose Model:", font=ctk.CTkFont(size=14))
        self.label_model.pack(pady=5)
        
        self.model_var = tk.StringVar(value="llama3:8b")
        self.model_dropdown = ctk.CTkComboBox(self, values=["llama3:8b", "gpt-oss:120b-cloud"], variable=self.model_var)
        self.model_dropdown.pack(pady=5)
        
        # Status Log Box
        self.status_box = ctk.CTkTextbox(self, width=400, height=150, activate_scrollbars=True)
        self.status_box.pack(pady=20)
        self.log_status("System Ready. Click 'Start Talking' to interact.")
        
        # Main Voice Activation Button
        self.action_btn = ctk.CTkButton(self, text="Start Talking", command=self.start_voice_thread, fg_color="#2ecc71", hover_color="#27ae60", font=ctk.CTkFont(size=16, weight="bold"))
        self.action_btn.pack(pady=10)

    def log_status(self, text):
        """Helper to print logs into the GUI textbox safely across threads."""
        # CustomTkinter textboxes handle basic threading well, 
        # but inserting on the main thread loop is ideal.
        self.status_box.insert(tk.END, text + "\n")
        self.status_box.see(tk.END)

    def speak_text(self, text):
        """Initializes and runs TTS entirely within the background thread context to avoid thread crashes."""
        try:
            engine = pyttsx3.init()
            # Optional: Adjust speech rate (default is often too fast)
            engine.setProperty('rate', 175) 
            engine.say(text)
            engine.runAndWait()
        except Exception as e:
            self.log_status(f"[TTS Error]: {str(e)}")

    def start_voice_thread(self):
        """Runs the voice loop in a separate thread so the GUI doesn't freeze."""
        if not self.is_listening:
            self.is_listening = True
            self.action_btn.configure(text="Listening...", fg_color="#e74c3c", hover_color="#c0392b")
            threading.Thread(target=self.process_voice_interaction, daemon=True).start()

    def process_voice_interaction(self):
        recognizer = sr.Recognizer()
        selected_model = self.model_var.get()
        
        with sr.Microphone() as source:
            try:
                self.log_status("Listening to your mic...")
                recognizer.adjust_for_ambient_noise(source, duration=1)
                audio = recognizer.listen(source, timeout=5, phrase_time_limit=8)
                
                self.log_status("Processing speech...")
                user_text = recognizer.recognize_google(audio)
                self.log_status(f"You said: {user_text}")
                
                self.log_status(f"Sending to {selected_model}...")
                
                # Fetch AI response via Ollama
                response = ollama.chat(model=selected_model, messages=[
                    {'role': 'system', 'content': 'You are a concise voice assistant. Give brief, natural answers suitable for speech. Limit responses to 1-2 sentences.'},
                    {'role': 'user', 'content': user_text}
                ])
                
                ai_response = response['message']['content'].strip()
                self.log_status(f"AI: {ai_response}")
                
                # Speak out loud inside the worker thread
                self.speak_text(ai_response)
                print(f"AI Response: {ai_response}")  # For debugging purposes
                
            except sr.WaitTimeoutError:
                self.log_status("Error: No speech detected.")
            except sr.UnknownValueError:
                self.log_status("Error: Could not understand the audio.")
            except Exception as e:
                self.log_status(f"System Error: {str(e)}")
            finally:
                # Reset button state back to ready on the main thread safely
                self.is_listening = False
                self.action_btn.configure(text="Start Talking", fg_color="#2ecc71", hover_color="#27ae60")

if __name__ == "__main__":
    app = VoiceAIAssistant()
    app.mainloop()