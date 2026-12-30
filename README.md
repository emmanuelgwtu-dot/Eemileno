# 🤖 Eemileno

**Your Personal Desktop AI Assistant**

Eemileno is a personal AI desktop assistant built with Python. It combines local AI chat, voice responses, and speech recognition to create an interactive desktop experience.

## ✨ Features

- 💬 AI-powered conversations using Ollama.
- 🧠 Local AI model support.
- 🎙️ Voice input using Vosk speech recognition.
- 🔊 Text-to-speech responses using pyttsx3.
- 🖥️ Desktop interface built with PySide6.
- 🎨 Modern dark-themed interface.

## 🛠️ Technologies Used

- Python
- PySide6
- Ollama
- Qwen3 1.7B
- Vosk
- SoundDevice
- pyttsx3

## 📋 Requirements

- Windows 10 or later
- Python 3.12 recommended
- Ollama
- A microphone for voice input

## ⚙️ Installation

### 1. Clone the repository

```bash
git clone https://github.com/emmanuelgwtu-dot/Eemileno.git
cd Eemileno
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the environment

Windows PowerShell:

```powershell
.\venv\Scripts\Activate.ps1
```

### 4. Install dependencies

Install the required Python packages:

```bash
pip install PySide6 pyttsx3 sounddevice numpy scipy vosk
```

### 5. Install Ollama

Download Ollama from:

https://ollama.com

Then download the model:

```bash
ollama pull qwen3:1.7b
```

Make sure Ollama is running.

### 6. Download the Vosk speech recognition model

Download `vosk-model-small-en-us-0.15` from:

https://alphacephei.com/vosk/models

Extract it into the project's `models` directory.

The expected structure is:

```text
Eemileno/
├── main.py
├── models/
│   └── vosk-model-small-en-us-0.15-fixed/
├── README.md
└── .gitignore
```

If you use a different folder name, update `MODEL_PATH` in `main.py`.

### 7. Run Eemileno

```bash
python main.py
```

## 🚧 Project Status

Eemileno is currently under development. New features, improvements, and optimizations are planned.

## 🔮 Future Plans

- Improved speech recognition.
- More natural conversations.
- Additional desktop automation features.
- Customizable assistant settings.
- Improved user interface.

## 👨‍💻 Developer

**Adebiyi Emmanuel**

GitHub: https://github.com/emmanuelgwtu-dot

---

If you find this project interesting, feel free to explore the code and contribute!
## 🖥️ Application Preview

![Eemileno Desktop Interface](screenshots/eemileno-interface.webp)
