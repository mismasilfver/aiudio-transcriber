"""Utility functions for file handling and validation."""

import logging
import os
import re
import tempfile
from pathlib import Path
from urllib.parse import urlparse

import requests

from config import SUPPORTED_AUDIO_TYPES, get_output_directory

logger = logging.getLogger(__name__)


def is_valid_audio_file(file_path):
    """Check if file has a supported audio extension."""
    ext = Path(file_path).suffix.lower()
    return ext in SUPPORTED_AUDIO_TYPES


def validate_audio_file(file_path):
    """Validate that file exists and is a supported audio type."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"File not found: {file_path}")
    if not path.is_file():
        raise ValueError(f"Not a file: {file_path}")
    if not is_valid_audio_file(file_path):
        ext = path.suffix.lower()
        supported = ', '.join(SUPPORTED_AUDIO_TYPES)
        msg = f"Unsupported file type: {ext}. Supported: {supported}"
        raise ValueError(msg)
    return True


def is_valid_url(url):
    """Check if string is a valid HTTP/HTTPS URL."""
    try:
        result = urlparse(url)
        return all([result.scheme in ('http', 'https'), result.netloc])
    except Exception:
        return False


def sanitize_filename(filename):
    """Sanitize filename for safe filesystem use."""
    filename = re.sub(r'[^\w\s.-]', '', filename)
    filename = re.sub(r'\s+', '_', filename)
    return filename[:100]


def download_audio_from_url(url, temp_dir=None):
    """Download audio from URL to a temporary file.

    Args:
        url: HTTP/HTTPS URL to download
        temp_dir: Optional temp directory path

    Returns:
        Path to downloaded temporary file

    Raises:
        ValueError: If URL is invalid
        requests.RequestException: If download fails
    """
    if not is_valid_url(url):
        raise ValueError(f"Invalid URL: {url}")

    logger.info(f"Downloading audio from: {url}")

    response = requests.get(url, stream=True, timeout=30)
    response.raise_for_status()

    url_path = urlparse(url).path
    original_name = Path(url_path).name or 'downloaded_audio'
    safe_name = sanitize_filename(original_name)

    if not any(safe_name.lower().endswith(ext) for ext in SUPPORTED_AUDIO_TYPES):
        safe_name += '.mp3'

    if temp_dir:
        temp_path = Path(temp_dir) / safe_name
    else:
        fd, temp_path = tempfile.mkstemp(suffix=Path(safe_name).suffix)
        os.close(fd)
        temp_path = Path(temp_path)

    with open(temp_path, 'wb') as f:
        for chunk in response.iter_content(chunk_size=8192):
            if chunk:
                f.write(chunk)

    logger.info(f"Downloaded to: {temp_path}")
    return temp_path


def get_output_path(source_path, suffix='.txt', is_url_source=False,
                    allow_overwrite=False):
    """Generate output file path based on source and user settings.

    Args:
        source_path: Path to source audio file
        suffix: Output file extension
        is_url_source: If True, use 'transcription' as base name
        allow_overwrite: If True, return path even if file exists

    Returns:
        Path object for output file
    """
    source = Path(source_path)

    if is_url_source:
        base_name = 'transcription'
    else:
        base_name = source.stem

    output_dir = get_output_directory()
    if output_dir is None:
        if is_url_source:
            # For URL sources, use home directory (not temp directory)
            output_dir = Path.home()
        else:
            # For file sources, use source file's directory
            output_dir = source.parent

    output_path = output_dir / f"{base_name}{suffix}"

    if allow_overwrite:
        return output_path

    counter = 1
    while output_path.exists():
        fmt = f"{base_name}_{counter}{suffix}"
        output_path = output_dir / fmt
        counter += 1

    return output_path


def write_transcription_files(
    transcription_text, source_path, metadata=None,
    is_url_source=False, allow_overwrite=False
):
    """Write transcription to both .txt and .md files.

    Args:
        transcription_text: The transcribed text
        source_path: Original audio file path (for naming)
        metadata: Optional dict with model, date, etc.
        is_url_source: If True, use 'transcription' as base name
        allow_overwrite: If True, overwrite existing files

    Returns:
        Tuple of (txt_path, md_path)
    """
    txt_path = get_output_path(
        source_path, '.txt', is_url_source, allow_overwrite
    )
    md_path = get_output_path(
        source_path, '.md', is_url_source, allow_overwrite
    )

    with open(txt_path, 'w', encoding='utf-8') as f:
        f.write(transcription_text)

    with open(md_path, 'w', encoding='utf-8') as f:
        f.write("# Transcription\n\n")
        if metadata:
            f.write(f"**Source:** {metadata.get('source', 'Unknown')}\n\n")
            f.write(f"**Date:** {metadata.get('date', 'Unknown')}\n\n")
            f.write(f"**Model:** {metadata.get('model', 'Unknown')}\n\n")
            f.write("---\n\n")
        f.write(transcription_text)

    logger.info(f"Wrote transcription files: {txt_path}, {md_path}")
    return txt_path, md_path
