"""End-to-end integration tests."""

from pathlib import Path
from unittest.mock import Mock, patch

import pytest


class TestTranscriberEngineIntegration:
    """Integration tests with mocked external dependencies."""

    @patch('faster_whisper.WhisperModel')
    @patch('requests.post')
    def test_full_workflow_local_file(self, mock_post, mock_whisper, tmp_path):
        """Complete workflow: transcribe file and generate summary."""
        from transcriber_engine import TranscriberEngine

        # Setup mock Whisper
        mock_segment = Mock()
        mock_segment.text = "This is a test transcription."
        mock_segment.start = 0.0
        mock_segment.end = 3.0

        mock_model = Mock()
        mock_model.transcribe.return_value = ([mock_segment], Mock())
        mock_whisper.return_value = mock_model

        # Setup mock Ollama
        mock_post.return_value.json.return_value = {
            'message': {'content': 'Summary of the transcription.'}
        }
        mock_post.return_value.status_code = 200

        # Create test audio file
        audio_file = tmp_path / 'test.mp3'
        audio_file.write_text('fake content')

        # Run workflow
        engine = TranscriberEngine(model_size='tiny')

        # Transcribe and save
        result = engine.transcribe_file(str(audio_file))
        output = engine.save_transcription(
            result,
            str(audio_file),
            generate_summary=False
        )

        # Verify files created with same base name
        assert Path(output['txt_path']).exists()
        assert Path(output['md_path']).exists()
        assert output['txt_path'].endswith('test.txt')
        assert output['md_path'].endswith('test.md')

    @patch('faster_whisper.WhisperModel')
    @patch('transcriber_engine.download_audio_from_url')
    def test_url_transcription_saves_as_transcription_txt(
        self, mock_download, mock_whisper, tmp_path
    ):
        """URL transcription should save as transcription.txt."""
        from transcriber_engine import TranscriberEngine

        # Setup mock Whisper
        mock_segment = Mock()
        mock_segment.text = "Downloaded audio content."
        mock_segment.start = 0.0
        mock_segment.end = 2.0

        mock_model = Mock()
        mock_model.transcribe.return_value = ([mock_segment], Mock())
        mock_whisper.return_value = mock_model

        # Setup mock download
        temp_audio = tmp_path / 'downloaded.mp3'
        temp_audio.write_text('fake audio')
        mock_download.return_value = str(temp_audio)

        # Run workflow
        engine = TranscriberEngine(model_size='tiny')
        result = engine.transcribe_url('https://example.com/audio.mp3')
        output = engine.save_transcription(
            result,
            result['temp_path'],
            is_url_source=True,
            generate_summary=False
        )

        assert 'Downloaded audio' in result['text']
        assert 'transcription' in output['txt_path']
        assert 'transcription' in output['md_path']


class TestConfigIntegration:
    """Integration tests for configuration persistence."""

    def test_settings_roundtrip(self, tmp_path):
        """Save and retrieve settings across operations."""
        from config import set_output_directory, get_output_directory

        with pytest.MonkeyPatch.context() as mp:
            mp.setattr('config.SETTINGS_FILE', tmp_path / 'settings.json')

            # Initially None
            assert get_output_directory() is None

            # Set and verify
            test_dir = tmp_path / 'output'
            test_dir.mkdir()
            set_output_directory(str(test_dir))

            result = get_output_directory()
            assert result == test_dir


class TestUtilsIntegration:
    """Integration tests for utility functions."""

    @patch('utils.requests.get')
    def test_download_and_validate_audio(self, mock_get, tmp_path):
        """Download audio and validate it's recognized."""
        from utils import download_audio_from_url, is_valid_audio_file

        mock_response = Mock()
        mock_response.iter_content.return_value = [b'audio data']
        mock_response.headers = {}
        mock_get.return_value = mock_response

        result = download_audio_from_url('https://example.com/audio.mp3', str(tmp_path))

        assert result.exists()
        assert is_valid_audio_file(str(result))
