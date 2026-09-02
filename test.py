# # from speech.stt import SpeechRecognizer
# # from speech.tts import SpeechEngine
# # import time


# # # def testTTS():
# # #     stt = SpeechRecognizer(debug=True)
# # #     text = stt.listen()
# # #     print(text)


# # # def testSTT():
# # #     tts = SpeechEngine(debug=True)

# # #     tts.speak("Hello. Welcome to your AI assistant.If you have any questions, feel free to ask me. I am here to help you with anything you need.")

# # #     while tts.is_speaking:
# # #         time.sleep(0.1)

# # # testSTT()



# # from ai.ollama_client import OllamaClient

# # tts = SpeechEngine(debug=True)


# # client = OllamaClient(debug=True)

# # print("Connected:", client.check_connection())

# # print()

# # print("Installed Models:")

# # print(client.list_models())

# # print()

# # reply = client.generate(
# #     "Who are you?"
# # )
# # tts.speak(reply)

# from ai.memory import MemoryManager

# memory = MemoryManager(debug=True)

# memory.clear()

# memory.add(
#     "user",
#     "Hello"
# )

# memory.add(
#     "assistant",
#     "Hi! Nice to meet you."
# )

# memory.add(
#     "user",
#     "What is AI?"
# )

# print(memory.get_history())

# print()

# print(memory.build_prompt())

from ai.ollama_client import OllamaClient
from speech.tts import SpeechEngine
import time

client = OllamaClient(debug=True)
tts = SpeechEngine(debug=True)

reply = client.generate("Who are you?")

print(reply)

tts.speak(reply)

while tts.is_speaking:
    time.sleep(0.1)

print("Finished")