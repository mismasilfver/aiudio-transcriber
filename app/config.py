"""Configuration constants and settings for AIudio Transcriber."""

import json
import os
from pathlib import Path

# Audio file types supported for transcription
SUPPORTED_AUDIO_TYPES = {
    '.mp3', '.mp4', '.wav', '.m4a', '.ogg', '.flac', '.webm', '.mka'
}

# Whisper model sizes available for selection
WHISPER_MODELS = [
    'tiny',
    'base',
    'small',
    'medium',
    'large',
    'large-v3'
]

# Default Whisper model
DEFAULT_WHISPER_MODEL = 'base'

# Device settings for faster-whisper
# 'cpu' is recommended for Apple Silicon (M1/M2/M3)
# 'cuda' for NVIDIA GPUs
WHISPER_DEVICE = 'cpu'

# Compute type for faster-whisper
# 'int8' for CPU/Apple Silicon (fastest)
# 'float16' for GPU (good balance)
# 'float32' for maximum precision
WHISPER_COMPUTE_TYPE = 'int8'

# CPU threads for transcription (Apple Silicon benefits from multiple threads)
WHISPER_CPU_THREADS = 4

# Ollama model for summary generation
SUMMARY_MODEL = 'gemma4:e4b'

# Settings file path
SETTINGS_DIR = Path.home() / '.aiudio'
SETTINGS_FILE = SETTINGS_DIR / 'settings.json'


def get_settings():
    """Load user settings from file, creating defaults if missing."""
    if SETTINGS_FILE.exists():
        with open(SETTINGS_FILE, 'r') as f:
            return json.load(f)
    return {'output_directory': None}


def save_settings(settings):
    """Save user settings to file."""
    SETTINGS_DIR.mkdir(parents=True, exist_ok=True)
    with open(SETTINGS_FILE, 'w') as file:
        json.dump(settings, file)


def get_output_directory():
    """Get configured output directory, or None for source-directory fallback."""
    settings = get_settings()
    output_dir = settings.get('output_directory')
    if output_dir and os.path.isdir(output_dir):
        return Path(output_dir)
    return None


def set_output_directory(directory):
    """Set user-configured output directory."""
    settings = get_settings()
    settings['output_directory'] = str(directory) if directory else None
    save_settings(settings)
