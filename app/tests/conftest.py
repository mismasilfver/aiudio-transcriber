"""Shared fixtures for tests."""

import pytest


@pytest.fixture
def mock_ollama_responses():
    """Return mock Ollama API response structures."""
    return {
        'success': {
            'message': {'content': 'This is a test summary.'}
        },
        'error': {'error': 'Model not found'},
    }


@pytest.fixture
def temp_audio_file(tmp_path):
    """Create a temporary audio file for testing."""
    audio_file = tmp_path / 'test_audio.mp3'
    audio_file.write_text('fake audio content')
    return str(audio_file)
