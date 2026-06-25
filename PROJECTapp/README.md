# 🎙️ Voice Attendance

A futuristic Streamlit app that takes attendance **by voice**. Call out a roll
number and/or a student's name — matched students are auto-marked **Present**
and everyone else is auto-detected as **Absent**. You can override any row
manually and export the register as CSV.

Transcription is powered by a **Hugging Face Whisper model** (`openai/whisper-large-v3`)
served via the **Hugging Face Inference API**.

---

## ✨ Features

- 🎤 **Voice roll-call** — record in the browser, no extra hardware.
- 🧠 **Auto-detection** — say the roll number *or* the name (fuzzy-matched, so
  small mispronunciations still match).
- 🟢 **Auto-fill present / absent** — anyone not called is automatically absent.
- ✏️ **Manual override** — tick/untick any student in the register.
- 📤 **CSV export** — download the day's attendance.
- 🪐 **Neon / glassmorphism UI** — dark, animated, "future-like" design.

---

## 🚀 Setup

The virtual environment, `.env`, `.gitignore`, and `requirements.txt` are
already created.

1. **Add your secret token.** Open `.env` and replace the placeholder:

   ```env
   HF_TOKEN=hf_...your real token...
   ```

   Create a free token (role "Read") at
   <https://huggingface.co/settings/tokens>. You can switch the model with
   `WHISPER_MODEL` (e.g. `openai/whisper-small` for a faster, lighter option).

2. **Activate the virtual environment** (already created as `.venv`):

   - PowerShell: `.\.venv\Scripts\Activate.ps1`
   - cmd: `.\.venv\Scripts\activate.bat`
   - Git Bash: `source .venv/Scripts/activate`

3. **Install dependencies** (run once):

   ```bash
   pip install -r requirements.txt
   ```

4. **Run the app:**

   ```bash
   streamlit run app.py
   ```

   It opens at <http://localhost:8501>. Allow microphone access when prompted.

---

## 🗣️ How to use

1. Make sure your class roster is loaded (sidebar → upload a `roll_no, name`
   CSV, or edit `data/students.csv`).
2. Click the **record** button and speak, e.g.:
   > "Roll number three, Rohan Gupta. Number five, Vivaan Reddy."
3. Stop recording — the app transcribes, detects the students, and marks them
   present. Repeat for more students; detections accumulate.
4. Fix anything by hand in the **Attendance register**, then **Download CSV**.

> Tip: the **Name match sensitivity** slider in the sidebar controls how
> forgiving name matching is.

---

## 📁 Project structure

```
PROJECTapp/
├── app.py                # Streamlit UI + flow
├── core/
│   ├── transcribe.py     # Hugging Face Whisper transcription
│   └── match.py          # number/name detection logic
├── data/
│   └── students.csv      # sample roster (roll_no, name)
├── .env                  # your secret key (git-ignored)
├── .env.example          # template
├── .gitignore
├── requirements.txt
└── .venv/                # virtual environment (git-ignored)
```

---

## 🔒 Notes

- `.env` and `.venv/` are git-ignored — your token is never committed.
- The Hugging Face Inference API has a free tier (rate-limited); heavy use may
  need a paid plan. The first call to a model can be slow while it "warms up".
- Audio is sent to Hugging Face only for transcription and is not stored by this app.
