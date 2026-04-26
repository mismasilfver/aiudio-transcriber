"""Core transcription engine with lazy initialization."""

import logging
import subprocess
from datetime import datetime
from pathlib import Path

import requests

from config import (
    DEFAULT_WHISPER_MODEL,
    SUMMARY_MODEL,
    WHISPER_DEVICE,
    WHISPER_COMPUTE_TYPE,
    WHISPER_CPU_THREADS,
)
from utils import (
    download_audio_from_url,
    validate_audio_file,
    write_transcription_files,
)

logger = logging.getLogger(__name__)


class TranscriberEngine:
    """Central abstraction for audio transcription and summarization.

    Uses lazy initialization to avoid side effects on import.
    Caches expensive resources until first access.
    """

    def __init__(self, model_size=None):
        """Initialize engine with configurable model size.

        Args:
            model_size: Whisper model size (tiny, base, small, medium, large,
                large-v3). Defaults to 'base'.
        """
        self.model_size = model_size or DEFAULT_WHISPER_MODEL
        self._whisper_model = None
        self._ollama_process = None

    @property
    def _get_whisper_model(self):
        """Lazy-load Whisper model on first access."""
        if self._whisper_model is None:
            from faster_whisper import WhisperModel
            logger.info(
                f"Loading Whisper model: {self.model_size} "
                f"(device={WHISPER_DEVICE}, compute={WHISPER_COMPUTE_TYPE})"
            )
            self._whisper_model = WhisperModel(
                self.model_size,
                device=WHISPER_DEVICE,
                compute_type=WHISPER_COMPUTE_TYPE,
                cpu_threads=WHISPER_CPU_THREADS,
            )
        return self._whisper_model

    def transcribe_file(self, file_path):
        """Transcribe an audio file to text.

        Args:
            file_path: Path to audio file (mp3, wav, etc.)

        Returns:
            Dict with 'text' (full transcription) and 'segments' list.

        Raises:
            FileNotFoundError: If file does not exist.
            ValueError: If file type is not supported.
        """
        validate_audio_file(file_path)
        logger.info(f"Transcribing: {file_path}")

        segments_list, info = self._get_whisper_model.transcribe(
            file_path,
            beam_size=5,
            best_of=5,
            condition_on_previous_text=True,
        )

        full_text_parts = []
        segments_output = []

        for segment in segments_list:
            full_text_parts.append(segment.text)
            segments_output.append({
                'text': segment.text,
                'start': segment.start,
                'end': segment.end,
            })

        return {
            'text': ' '.join(full_text_parts).strip(),
            'segments': segments_output,
            'language': info.language,
        }

    def transcribe_url(self, url, temp_dir=None):
        """Download and transcribe audio from URL.

        Args:
            url: HTTP/HTTPS URL to audio file.
            temp_dir: Optional directory for temporary download.

        Returns:
            Dict with transcription result and temp file path.
            Caller must clean up temp file when done.
        """
        temp_path = download_audio_from_url(url, temp_dir)
        result = self.transcribe_file(str(temp_path))
        result['temp_path'] = str(temp_path)
        return result

    def download_audio_from_url(self, url, temp_dir=None):
        """Download audio from URL to a temporary file.

        Delegates to utils.download_audio_from_url.

        Args:
            url: HTTP/HTTPS URL to download.
            temp_dir: Optional temp directory path.

        Returns:
            Path to downloaded temporary file.
        """
        return download_audio_from_url(url, temp_dir)

    def generate_summary(self, transcription_text):
        """Generate summary of transcription using Ollama.

        Args:
            transcription_text: Full transcription text to summarize.

        Returns:
            Summary text from gemma4:e4b model.

        Raises:
            Exception: If Ollama API request fails.
        """
        prompt = (
            f"Summarize the following audio transcription. "
            f"Be concise but capture key points:\n\n{transcription_text}"
        )

        response = requests.post(
            'http://localhost:11434/api/chat',
            json={
                'model': SUMMARY_MODEL,
                'messages': [{'role': 'user', 'content': prompt}],
                'stream': False,
            },
            timeout=120,
        )
        response.raise_for_status()

        data = response.json()
        return data['message']['content']

    def start_ollama(self):
        """Start Ollama server as subprocess.

        Returns:
            True if started successfully, False if already running.

        Raises:
            RuntimeError: If Ollama is not installed or fails to start.
        """
        if self._ollama_process is not None:
            if self._ollama_process.poll() is None:
                logger.info("Ollama already running")
                return False

        try:
            self._ollama_process = subprocess.Popen(
                ['ollama', 'serve'],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            logger.info(f"Started Ollama server (PID: {self._ollama_process.pid})")
            return True
        except FileNotFoundError:
            raise RuntimeError(
                "Ollama not found. Please install from https://ollama.com"
            )

    def stop_ollama(self):
        """Stop Ollama server subprocess.

        Null-safe: handles case where process was never started.
        """
        if self._ollama_process is not None:
            logger.info("Stopping Ollama server")
            self._ollama_process.terminate()
            try:
                self._ollama_process.wait(timeout=5)
            except subprocess.TimeoutExpired:
                self._ollama_process.kill()
            self._ollama_process = None

    def save_transcription(
        self, result, source_path, is_url_source=False,
        allow_overwrite=False, generate_summary=False
    ):
        """Save already-transcribed result to .txt and .md files.

        Args:
            result: Transcription result dict from transcribe_file/url.
            source_path: Path to source file (used for naming).
            is_url_source: If True, use 'transcription' as base name.
            allow_overwrite: If True, overwrite existing files.
            generate_summary: Whether to generate and save summary.

        Returns:
            Dict with paths to created files.
        """
        metadata = {
            'source': Path(source_path).name,
            'date': datetime.now().isoformat(),
            'model': self.model_size,
        }

        txt_path, md_path = write_transcription_files(
            result['text'],
            source_path,
            metadata,
            is_url_source=is_url_source,
            allow_overwrite=allow_overwrite,
        )

        output = {
            'txt_path': str(txt_path),
            'md_path': str(md_path),
            'transcription': result,
        }

        if generate_summary:
            summary = self.generate_summary(result['text'])
            output['summary'] = summary

            with open(md_path, 'a', encoding='utf-8') as f:
                f.write(f"\n\n## Summary\n\n{summary}\n")

        return output

    def transcribe_and_save(self, file_path, generate_summary=False):
        """Transcribe audio and save to .txt and .md files.

        Args:
            file_path: Path to audio file.
            generate_summary: Whether to also generate and save summary.

        Returns:
            Dict with paths to created files and transcription result.
        """
        result = self.transcribe_file(file_path)
        return self.save_transcription(
            result, file_path, generate_summary=generate_summary
        )

    def __del__(self):
        """Cleanup on destruction. Null-safe."""
        self.stop_ollama()
