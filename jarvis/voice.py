"""Optional voice mode: speech-to-text in, text-to-speech out (pip install -r requirements-voice.txt)."""
from __future__ import annotations


class Voice:
    def __init__(self):
        import pyttsx3
        import speech_recognition as sr

        self.sr = sr
        self.recognizer = sr.Recognizer()
        self.tts = pyttsx3.init()

    def listen(self) -> str | None:
        with self.sr.Microphone() as source:
            self.recognizer.adjust_for_ambient_noise(source, duration=0.5)
            audio = self.recognizer.listen(source, timeout=8, phrase_time_limit=15)
        try:
            return self.recognizer.recognize_google(audio, language="en-GB")
        except (self.sr.UnknownValueError, self.sr.RequestError):
            return None

    def say(self, text: str) -> None:
        self.tts.say(text)
        self.tts.runAndWait()
