"""Unit tests for config module."""

import json
from pathlib import Path

import pytest


class TestConfigConstants:
    """Tests for configuration constants."""

    def test_supported_audio_types(self):
        """Should have expected audio file extensions."""
        from config import SUPPORTED_AUDIO_TYPES
        expected = {'.mp3', '.mp4', '.wav', '.m4a', '.ogg', '.flac', '.webm', '.mka'}
        assert SUPPORTED_AUDIO_TYPES == expected

    def test_whisper_models_list(self):
        """Should have all expected model sizes."""
        from config import WHISPER_MODELS
        assert WHISPER_MODELS == ['tiny', 'base', 'small', 'medium', 'large', 'large-v3']

    def test_default_whisper_model(self):
        """Default should be 'base'."""
        from config import DEFAULT_WHISPER_MODEL
        assert DEFAULT_WHISPER_MODEL == 'base'

    def test_summary_model(self):
        """Summary model should be gemma4:e4b."""
        from config import SUMMARY_MODEL
        assert SUMMARY_MODEL == 'gemma4:e4b'


class TestSettingsManagement:
    """Tests for settings persistence."""

    def test_get_settings_returns_defaults_when_no_file(self, tmp_path):
        """Should return defaults when settings file doesn't exist."""
        from config import get_settings, SETTINGS_FILE

        with pytest.MonkeyPatch.context() as mp:
            mp.setattr('config.SETTINGS_FILE', tmp_path / 'nonexistent.json')
            settings = get_settings()
            assert settings == {'output_directory': None}

    def test_save_and_load_settings(self, tmp_path):
        """Should persist and retrieve settings."""
        from config import save_settings, get_settings

        with pytest.MonkeyPatch.context() as mp:
            settings_file = tmp_path / 'settings.json'
            mp.setattr('config.SETTINGS_FILE', settings_file)

            save_settings({'output_directory': '/test/path'})
            settings = get_settings()

            assert settings['output_directory'] == '/test/path'

    def test_get_output_directory_returns_none_when_not_set(self, tmp_path):
        """Should return None when no output directory configured."""
        from config import get_output_directory

        with pytest.MonkeyPatch.context() as mp:
            mp.setattr('config.SETTINGS_FILE', tmp_path / 'settings.json')
            result = get_output_directory()
            assert result is None

    def test_get_output_directory_returns_path_when_valid(self, tmp_path):
        """Should return Path when valid directory configured."""
        from config import get_output_directory, save_settings

        with pytest.MonkeyPatch.context() as mp:
            settings_file = tmp_path / 'settings.json'
            mp.setattr('config.SETTINGS_FILE', settings_file)

            save_settings({'output_directory': str(tmp_path)})
            result = get_output_directory()

            assert isinstance(result, Path)
            assert result == tmp_path

    def test_set_output_directory_saves_to_settings(self, tmp_path):
        """Should save directory to settings file."""
        from config import set_output_directory, get_settings

        with pytest.MonkeyPatch.context() as mp:
            settings_file = tmp_path / 'settings.json'
            mp.setattr('config.SETTINGS_FILE', settings_file)

            set_output_directory(tmp_path)
            settings = get_settings()

            assert settings['output_directory'] == str(tmp_path)
