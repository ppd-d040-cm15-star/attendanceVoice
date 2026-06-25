"""Speech-to-text via a Hugging Face Whisper model (Inference API).

The browser records audio (st.audio_input) and hands us raw bytes; we send them
to a Hugging Face-hosted speech-recognition model and get back the transcript.
"""

from __future__ import annotations

import os

DEFAULT_MODEL = "openai/whisper-large-v3"


class TranscriptionError(RuntimeError):
    """Raised when transcription can't be performed (missing token, API error)."""


def _get_token() -> str:
    token = os.getenv("HF_TOKEN", "").strip()
    if not token or token == "hf_your_token_here":
        raise TranscriptionError(
            "No Hugging Face token found. Add HF_TOKEN to your .env file "
            "(create one at https://huggingface.co/settings/tokens)."
        )
    return token


def transcribe_audio(audio_bytes: bytes, filename: str = "rollcall.wav") -> str:
    """Transcribe recorded audio to text. Returns the transcript string."""
    if not audio_bytes:
        raise TranscriptionError("No audio was recorded.")

    # Imported lazily so the rest of the app loads even if the package is missing.
    from huggingface_hub import InferenceClient

    model = os.getenv("WHISPER_MODEL", DEFAULT_MODEL).strip() or DEFAULT_MODEL
    client = InferenceClient(token=_get_token())

    try:
        result = client.automatic_speech_recognition(audio_bytes, model=model)
    except Exception as exc:  # noqa: BLE001 - surface any API failure to the UI
        raise TranscriptionError(f"Transcription failed: {exc}") from exc

    # InferenceClient returns an object with a `.text` attribute (or a plain str).
    text = result if isinstance(result, str) else getattr(result, "text", "")
    return (text or "").strip()
