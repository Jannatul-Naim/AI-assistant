from unittest.mock import MagicMock

from speech.stt import (
    SpeechRecognizer
)


def test_recognize_audio():

    recognizer = (
        SpeechRecognizer()
    )

    fake_audio = MagicMock()

    recognizer.recognizer.recognize_google = (
        MagicMock(
            return_value="hello world"
        )
    )

    result = (
        recognizer.recognize_audio(
            fake_audio
        )
    )

    assert (
        result
        == "hello world"
    )


def test_unknown_audio():

    import speech_recognition as sr

    recognizer = (
        SpeechRecognizer()
    )

    fake_audio = MagicMock()

    recognizer.recognizer.recognize_google = (
        MagicMock(
            side_effect=sr.UnknownValueError()
        )
    )

    result = (
        recognizer.recognize_audio(
            fake_audio
        )
    )

    assert result is None