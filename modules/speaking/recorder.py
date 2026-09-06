"""Audio recording utility for speaking practice."""
from __future__ import annotations

import logging
import os
import tempfile
import wave
from pathlib import Path
from typing import Any

logger = logging.getLogger(__name__)

RECORDINGS_DIR = Path(__file__).parent.parent.parent / "data" / "recordings"

# Ensure ffmpeg is findable by whisper (winget install path)
_FFMPEG_BIN = (
    Path(os.environ.get("LOCALAPPDATA", ""))
    / "Microsoft" / "WinGet" / "Packages"
    / "Gyan.FFmpeg_Microsoft.Winget.Source_8wekyb3d8bbwe"
    / "ffmpeg-8.1.1-full_build" / "bin"
)
if _FFMPEG_BIN.is_dir():
    os.environ["PATH"] = str(_FFMPEG_BIN) + os.pathsep + os.environ.get("PATH", "")


class AudioRecorder:
    """Audio recording using PyAudio (mic capture → WAV file)."""

    def __init__(self) -> None:
        self._pyaudio = None
        self._stream = None
        self._frames: list[bytes] = []
        self._recording = False
        self._file_path: str = ""
        RECORDINGS_DIR.mkdir(parents=True, exist_ok=True)

    @property
    def is_recording(self) -> bool:
        return self._recording

    @property
    def is_available(self) -> bool:
        try:
            import pyaudio
            return True
        except ImportError:
            return False

    def start(self) -> bool:
        """Start recording from default microphone."""
        try:
            import pyaudio
            self._pyaudio = pyaudio.PyAudio()
            self._frames = []
            self._stream = self._pyaudio.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=16000,
                input=True,
                frames_per_buffer=1024,
                stream_callback=self._callback,
            )
            self._stream.start_stream()
            self._recording = True
            logger.info("Recording started")
            return True
        except Exception as e:
            logger.error("Failed to start recording: %s", e)
            self._recording = False
            return False

    def stop(self) -> str | None:
        """Stop recording and save to WAV file. Returns file path."""
        if not self._recording or self._stream is None:
            return None

        try:
            self._stream.stop_stream()
            self._stream.close()
            if self._pyaudio:
                self._pyaudio.terminate()
            self._recording = False

            # Save WAV
            import time
            self._file_path = str(
                RECORDINGS_DIR / f"recording_{int(time.time())}.wav"
            )
            with wave.open(self._file_path, "wb") as wf:
                wf.setnchannels(1)
                wf.setsampwidth(self._pyaudio.get_sample_size(
                    __import__("pyaudio").paInt16
                ))
                wf.setframerate(16000)
                wf.writeframes(b"".join(self._frames))

            logger.info("Recording saved: %s", self._file_path)
            return self._file_path
        except Exception as e:
            logger.error("Failed to stop recording: %s", e)
            return None

    def _callback(self, in_data, frame_count, time_info, status):
        if self._recording:
            self._frames.append(in_data)
        return (in_data, __import__("pyaudio").paContinue)


# 模块级 Whisper 模型缓存：首次加载后常驻内存，避免每次转写重复加载（原实现每次 load_model）
_WHISPER_MODEL = None
_WHISPER_MODEL_NAME = "base"


def _get_whisper_model():
    """惰性加载并缓存 whisper 模型实例（线程安全由 GIL 保证，首次调用即加载一次）。"""
    global _WHISPER_MODEL
    if _WHISPER_MODEL is None:
        import whisper
        _WHISPER_MODEL = whisper.load_model(_WHISPER_MODEL_NAME)  # base model for speed
    return _WHISPER_MODEL


def transcribe_audio(file_path: str) -> str:
    """
    Transcribe audio file to text using local Whisper.
    Returns transcribed text or empty string on failure.
    """
    try:
        import whisper  # noqa: F401  (确保模块可用性检查与 _get_whisper_model 内一致)
        model = _get_whisper_model()
        result = model.transcribe(file_path)
        return result.get("text", "").strip()
    except ImportError:
        logger.warning("whisper not installed — transcription unavailable")
        return ""
    except Exception as e:
        logger.error("Transcription failed: %s", e)
        return ""


def record_and_transcribe() -> dict[str, str]:
    """Convenience: record audio and transcribe in one call."""
    recorder = AudioRecorder()
    # Return placeholder for UI-driven flow
    return {"status": "ready", "message": "Use the UI to record and transcribe"}
