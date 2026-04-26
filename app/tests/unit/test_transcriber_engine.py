"""Unit tests for TranscriberEngine following TDD principles."""

import subprocess
from unittest.mock import Mock, patch

import pytest


class TestTranscriberEngineInit:
    """Tests for TranscriberEngine initialization."""

    def test_lazy_initialization_no_side_effects_on_import(self):
        """Engine should not load models or start processes on instantiation."""
        with patch.dict('sys.modules', {'faster_whisper': Mock()}):
            from transcriber_engine import TranscriberEngine
            engine = TranscriberEngine()
            assert engine._whisper_model is None
            assert engine._ollama_process is None

    def test_default_whisper_model_size(self):
        """Default model size should be 'base'."""
        with patch.dict('sys.modules', {'faster_whisper': Mock()}):
            from transcriber_engine import TranscriberEngine
            engine = TranscriberEngine()
            assert engine.model_size == 'base'

    def test_custom_whisper_model_size(self):
        """Engine should accept custom model size."""
        with patch.dict('sys.modules', {'faster_whisper': Mock()}):
            from transcriber_engine import TranscriberEngine
            engine = TranscriberEngine(model_size='tiny')
            assert engine.model_size == 'tiny'


class TestTranscriberEngineWhisper:
    """Tests for Whisper transcription functionality."""

    @patch('faster_whisper.WhisperModel')
    def test_lazy_whisper_model_loading(self, mock_whisper_class):
        """Whisper model should only load when first accessed."""
        from transcriber_engine import TranscriberEngine
        engine = TranscriberEngine(model_size='tiny')
        assert engine._whisper_model is None

        _ = engine._get_whisper_model
        mock_whisper_class.assert_called_once_with(
            'tiny',
            device='cpu',
            compute_type='int8',
            cpu_threads=4,
        )

    @patch('faster_whisper.WhisperModel')
    def test_whisper_model_caching(self, mock_whisper_class):
        """Whisper model should be cached after first load."""
        from transcriber_engine import TranscriberEngine
        engine = TranscriberEngine(model_size='tiny')

        model1 = engine._get_whisper_model
        model2 = engine._get_whisper_model

        assert model1 is model2
        mock_whisper_class.assert_called_once_with(
            'tiny',
            device='cpu',
            compute_type='int8',
            cpu_threads=4,
        )

    @patch('faster_whisper.WhisperModel')
    def test_transcribe_file_returns_text_and_segments(self, mock_whisper_class, tmp_path):
        """Transcribe should return transcription text and segments."""
        from transcriber_engine import TranscriberEngine

        # Create real temp file
        audio_file = tmp_path / 'test.mp3'
        audio_file.write_text('fake audio')

        mock_segment = Mock()
        mock_segment.text = "Hello world"
        mock_segment.start = 0.0
        mock_segment.end = 2.0

        mock_model = Mock()
        mock_model.transcribe.return_value = (
            [mock_segment],
            Mock()
        )
        mock_whisper_class.return_value = mock_model

        engine = TranscriberEngine(model_size='tiny')
        result = engine.transcribe_file(str(audio_file))

        assert result['text'] == "Hello world"
        assert len(result['segments']) == 1
        assert result['segments'][0]['text'] == "Hello world"


class TestTranscriberEngineOllama:
    """Tests for Ollama summary functionality."""

    @patch('subprocess.Popen')
    @patch('transcriber_engine.requests.get')
    def test_start_ollama_server(self, mock_requests, mock_popen):
        """Should start ollama server via subprocess."""
        from transcriber_engine import TranscriberEngine

        mock_process = Mock()
        mock_process.poll.return_value = None
        mock_popen.return_value = mock_process

        mock_requests.return_value.status_code = 200

        engine = TranscriberEngine()
        engine.start_ollama()

        mock_popen.assert_called_once_with(
            ['ollama', 'serve'],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL
        )

    @patch('requests.post')
    def test_generate_summary_with_gemma(self, mock_post):
        """Should use gemma4:e4b model for summaries."""
        from transcriber_engine import TranscriberEngine

        mock_post.return_value.json.return_value = {
            'message': {'content': 'This is a summary.'}
        }
        mock_post.return_value.status_code = 200

        engine = TranscriberEngine()
        summary = engine.generate_summary("Long text to summarize")

        assert summary == 'This is a summary.'
        call_args = mock_post.call_args
        assert call_args[1]['json']['model'] == 'gemma4:e4b'

    @patch('subprocess.Popen')
    def test_stop_ollama_server(self, mock_popen):
        """Should terminate ollama process."""
        from transcriber_engine import TranscriberEngine

        mock_process = Mock()
        engine = TranscriberEngine()
        engine._ollama_process = mock_process

        engine.stop_ollama()

        mock_process.terminate.assert_called_once()
        assert engine._ollama_process is None


class TestTranscriberEngineFileHandling:
    """Tests for file and URL handling."""

    @patch('transcriber_engine.download_audio_from_url')
    def test_download_audio_from_url_integration(self, mock_download):
        """Should delegate URL downloading to utils."""
        from transcriber_engine import TranscriberEngine

        mock_download.return_value = '/tmp/downloaded.mp3'
        engine = TranscriberEngine()

        result = engine.download_audio_from_url('http://example.com/audio.mp3')

        assert result == '/tmp/downloaded.mp3'
        mock_download.assert_called_once_with(
            'http://example.com/audio.mp3',
            None
        )

    def test_null_safe_cleanup(self):
        """Cleanup should not fail if ollama_process is None."""
        from transcriber_engine import TranscriberEngine
        engine = TranscriberEngine()
        engine._ollama_process = None

        # Should not raise
        engine.stop_ollama()


class TestTranscriberEngineErrorHandling:
    """Tests for error handling."""

    def test_transcribe_invalid_file_type(self, tmp_path):
        """Should raise error for unsupported file types."""
        from transcriber_engine import TranscriberEngine
        engine = TranscriberEngine()

        # Create a file with unsupported extension
        txt_file = tmp_path / 'test.txt'
        txt_file.write_text('not audio')

        with pytest.raises(ValueError) as exc_info:
            engine.transcribe_file(str(txt_file))

        assert 'Unsupported file type' in str(exc_info.value)

    @patch('requests.post')
    def test_summary_handles_api_error(self, mock_post):
        """Should handle Ollama API errors gracefully."""
        from transcriber_engine import TranscriberEngine
        mock_post.side_effect = Exception('Connection refused')

        engine = TranscriberEngine()

        with pytest.raises(Exception) as exc_info:
            engine.generate_summary("Text")

        assert 'Connection refused' in str(exc_info.value)
