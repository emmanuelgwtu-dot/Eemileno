
import sys
import json
import queue
import urllib.request
import urllib.error

import pyttsx3
import sounddevice as sd
from vosk import Model, KaldiRecognizer

from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QTextEdit,
    QLineEdit
)

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtGui import QFont


# =====================================
# CONFIGURATION
# =====================================

OLLAMA_URL = "http://localhost:11434/api/chat"
MODEL = "qwen3:1.7b"
MODEL_PATH = "models/vosk-model-small-en-us-0.15-fixed"
SAMPLE_RATE = 16000


# =====================================
# AI WORKER
# =====================================

class AIWorker(QThread):

    response_received = Signal(str)
    error_received = Signal(str)

    def __init__(self, messages):
        super().__init__()
        self.messages = messages

    def run(self):
        try:
            data = {
                "model": MODEL,
                "messages": self.messages,
                "stream": False,
                "think": False
            }

            request = urllib.request.Request(
                OLLAMA_URL,
                data=json.dumps(data).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST"
            )

            with urllib.request.urlopen(
                request, timeout=180
            ) as response:

                result = json.loads(
                    response.read().decode("utf-8")
                )

            answer = result["message"]["content"].strip()

            if not answer:
                answer = "I couldn't generate a response."

            self.response_received.emit(answer)

        except urllib.error.URLError as error:
            self.error_received.emit(
                "Cannot connect to Ollama. "
                "Please check that Ollama is running.\n"
                f"Details: {error}"
            )

        except Exception as error:
            self.error_received.emit(str(error))


# =====================================
# SPEECH WORKER
# =====================================

class SpeechWorker(QThread):

    speech_error = Signal(str)

    def __init__(self, text):
        super().__init__()
        self.text = text

    def run(self):
        try:
            engine = pyttsx3.init()
            engine.setProperty("rate", 175)
            engine.setProperty("volume", 1.0)

            engine.say(self.text)
            engine.runAndWait()
            engine.stop()

        except Exception as error:
            self.speech_error.emit(str(error))


# =====================================
# MICROPHONE WORKER
# =====================================

class ListeningWorker(QThread):

    transcript_received = Signal(str)
    error_received = Signal(str)

    def __init__(self):
        super().__init__()
        self.stop_event = False
        self.audio_queue = queue.Queue()

    def stop(self):
        self.stop_event = True

    def run(self):

        try:
            print("Loading Vosk model...")

            model = Model(MODEL_PATH)

            recognizer = KaldiRecognizer(
                model,
                SAMPLE_RATE
            )

            def audio_callback(
                indata, frames, time_info, status
            ):
                self.audio_queue.put(bytes(indata))

            recognized_text = []

            with sd.RawInputStream(
                samplerate=SAMPLE_RATE,
                blocksize=8000,
                dtype="int16",
                channels=1,
                callback=audio_callback
            ):

                while not self.stop_event:

                    try:
                        audio_data = self.audio_queue.get(
                            timeout=0.2
                        )

                        if recognizer.AcceptWaveform(audio_data):

                            result = json.loads(
                                recognizer.Result()
                            )

                            text = result.get(
                                "text", ""
                            ).strip()

                            if text:
                                recognized_text.append(text)

                    except queue.Empty:
                        continue

            # Process remaining audio
            while not self.audio_queue.empty():

                audio_data = self.audio_queue.get_nowait()

                if recognizer.AcceptWaveform(audio_data):

                    result = json.loads(
                        recognizer.Result()
                    )

                    text = result.get("text", "").strip()

                    if text:
                        recognized_text.append(text)

            final_result = json.loads(
                recognizer.FinalResult()
            )

            final_text = final_result.get(
                "text", ""
            ).strip()

            if final_text:
                recognized_text.append(final_text)

            transcript = " ".join(
                recognized_text
            ).strip()

            self.transcript_received.emit(transcript)

        except Exception as error:
            self.error_received.emit(str(error))


# =====================================
# MAIN EEMILENO APPLICATION
# =====================================

class Eemileno(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle("EEMILENO AI")
        self.resize(1100, 700)

        self.conversation = [
            {
                "role": "system",
                "content": (
                    "You are Eemileno, a personal AI assistant. "
                    "You are intelligent, polite, helpful and "
                    "conversational. Address your user as Emmanuel "
                    "when appropriate. Give clear explanations "
                    "and avoid unnecessarily long answers."
                )
            }
        ]

        self.worker = None
        self.speech_worker = None
        self.listening_worker = None

        self.voice_enabled = True

        self.setStyleSheet("""
            QMainWindow {
                background-color: #050b18;
            }

            QLabel {
                color: #d9f5ff;
            }

            QTextEdit {
                background-color: #09182b;
                color: #d9f5ff;
                border: 1px solid #123b61;
                border-radius: 10px;
                padding: 12px;
                font-size: 14px;
            }

            QLineEdit {
                background-color: #0b1b30;
                color: white;
                border: 1px solid #1676a8;
                border-radius: 8px;
                padding: 12px;
            }

            QPushButton {
                background-color: #087da8;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 12px;
                font-weight: bold;
            }

            QPushButton:hover {
                background-color: #10a9d9;
            }

            QPushButton:disabled {
                background-color: #263b50;
                color: #8496a8;
            }
        """)

        self.setup_ui()

    # =================================
    # USER INTERFACE
    # =================================

    def setup_ui(self):

        central = QWidget()
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(25, 20, 25, 20)

        header = QHBoxLayout()

        title = QLabel("EEMILENO")
        title.setFont(
            QFont("Arial", 24, QFont.Weight.Bold)
        )

        status = QLabel("● LOCAL AI SYSTEM")
        status.setStyleSheet("color: #00e5ff;")

        header.addWidget(title)
        header.addStretch()
        header.addWidget(status)

        main_layout.addLayout(header)

        # AI CORE

        self.core = QLabel("EEMILENO")
        self.core.setAlignment(Qt.AlignmentFlag.AlignCenter)

        self.core.setFont(
            QFont("Arial", 15, QFont.Weight.Bold)
        )

        self.core.setFixedSize(170, 170)

        self.core.setStyleSheet("""
            QLabel {
                background-color: #0b2745;
                color: #48dfff;
                border: 3px solid #159dd1;
                border-radius: 85px;
            }
        """)

        core_layout = QHBoxLayout()

        core_layout.addStretch()
        core_layout.addWidget(self.core)
        core_layout.addStretch()

        main_layout.addSpacing(20)
        main_layout.addLayout(core_layout)

        subtitle = QLabel(
            "PERSONAL ARTIFICIAL INTELLIGENCE"
        )

        subtitle.setAlignment(Qt.AlignmentFlag.AlignCenter)

        subtitle.setStyleSheet(
            "color: #4ccfff; letter-spacing: 3px;"
        )

        main_layout.addWidget(subtitle)

        # CHAT AREA

        self.chat = QTextEdit()
        self.chat.setReadOnly(True)

        self.chat.append(
            "EEMILENO: Local AI systems initialized. "
            "Hello! How can I help you?"
        )

        main_layout.addSpacing(20)
        main_layout.addWidget(self.chat)

        # INPUT AREA

        input_layout = QHBoxLayout()

        self.message_input = QLineEdit()

        self.message_input.setPlaceholderText(
            "Talk to Eemileno..."
        )

        self.message_input.returnPressed.connect(
            self.send_message
        )

        self.send_button = QPushButton("SEND")

        self.send_button.clicked.connect(
            self.send_message
        )

        self.mic_button = QPushButton("MIC")

        self.mic_button.clicked.connect(
            self.mic_message
        )

        self.voice_button = QPushButton("VOICE: ON")

        self.voice_button.setCheckable(True)
        self.voice_button.setChecked(True)

        self.voice_button.toggled.connect(
            self.toggle_voice
        )

        input_layout.addWidget(self.message_input)
        input_layout.addWidget(self.mic_button)
        input_layout.addWidget(self.voice_button)
        input_layout.addWidget(self.send_button)

        main_layout.addLayout(input_layout)

        footer = QLabel(
            "EEMILENO CORE v4.0 | POWERED BY LOCAL AI"
        )

        footer.setAlignment(Qt.AlignmentFlag.AlignCenter)

        footer.setStyleSheet(
            "color: #42617e; padding: 12px;"
        )

        main_layout.addWidget(footer)

    # =================================
    # SEND MESSAGE TO AI
    # =================================

    def send_message(self):

        message = self.message_input.text().strip()

        if not message:
            return

        if self.worker is not None and self.worker.isRunning():
            return

        self.chat.append(f"\nYOU: {message}")

        self.message_input.clear()

        self.chat.append(
            "\nEEMILENO: Processing your request..."
        )

        self.conversation.append({
            "role": "user",
            "content": message
        })

        self.message_input.setEnabled(False)
        self.send_button.setEnabled(False)

        self.worker = AIWorker(
            self.conversation.copy()
        )

        self.worker.response_received.connect(
            self.handle_response
        )

        self.worker.error_received.connect(
            self.handle_error
        )

        self.worker.start()

    # =================================
    # RECEIVE AI RESPONSE
    # =================================

    def handle_response(self, answer):

        self.conversation.append({
            "role": "assistant",
            "content": answer
        })

        self.chat.append(
            f"\nEEMILENO: {answer}"
        )

        if self.voice_enabled:
            self.speak(answer)

        self.finish_request()

    # =================================
    # TEXT TO SPEECH
    # =================================

    def speak(self, text):

        if (
            self.speech_worker is not None
            and self.speech_worker.isRunning()
        ):

            self.chat.append(
                "\nSYSTEM: Previous speech is still playing."
            )

            return

        self.speech_worker = SpeechWorker(text)

        self.speech_worker.speech_error.connect(
            self.handle_speech_error
        )

        self.speech_worker.start()

    def handle_speech_error(self, error):

        self.chat.append(
            f"\nVOICE SYSTEM ERROR: {error}"
        )

    # =================================
    # VOICE ON/OFF
    # =================================

    def toggle_voice(self, checked):

        self.voice_enabled = checked

        if checked:

            self.voice_button.setText("VOICE: ON")

            self.chat.append(
                "\nSYSTEM: Voice output activated."
            )

        else:

            self.voice_button.setText("VOICE: OFF")

            self.chat.append(
                "\nSYSTEM: Voice output deactivated."
            )

    # =================================
    # AI ERRORS
    # =================================

    def handle_error(self, error):

        self.chat.append(
            f"\nSYSTEM: {error}"
        )

        if (
            self.conversation
            and self.conversation[-1]["role"] == "user"
        ):
            self.conversation.pop()

        self.finish_request()

    def finish_request(self):

        self.message_input.setEnabled(True)
        self.send_button.setEnabled(True)

        self.message_input.setFocus()

        self.worker = None

    # =================================
    # MICROPHONE
    # =================================

    def mic_message(self):

        if (
            self.listening_worker is not None
            and self.listening_worker.isRunning()
        ):

            self.chat.append(
                "\nSYSTEM: Stopping microphone..."
            )

            self.mic_button.setText("STOPPING...")
            self.mic_button.setEnabled(False)

            self.listening_worker.stop()

            return

        self.chat.append(
            "\nEEMILENO: Listening... Speak now."
        )

        self.core.setText("LISTENING")
        self.mic_button.setText("STOP LISTENING")

        self.listening_worker = ListeningWorker()

        self.listening_worker.transcript_received.connect(
            self.handle_transcription
        )

        self.listening_worker.error_received.connect(
            self.handle_mic_error
        )

        self.listening_worker.finished.connect(
            self.listening_finished
        )

        self.listening_worker.start()

    def handle_transcription(self, text):

        if text:

            self.chat.append(
                f"\nSYSTEM: Recognized speech: {text}"
            )

            self.message_input.setText(text)

            self.send_message()

        else:

            self.chat.append(
                "\nSYSTEM: No speech was recognized. Try again."
            )

    def handle_mic_error(self, error):

        self.chat.append(
            f"\nMICROPHONE ERROR: {error}"
        )

    def listening_finished(self):

        self.mic_button.setText("MIC")
        self.mic_button.setEnabled(True)

        self.core.setText("EEMILENO")


# =====================================
# START APPLICATION
# =====================================

if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = Eemileno()
    window.show()

    sys.exit(app.exec())
