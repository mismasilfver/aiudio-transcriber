"""Unit tests for utils module."""

from pathlib import Path
from unittest.mock import Mock, patch, mock_open

import pytest
import requests


class TestAudioFileValidation:
    """Tests for audio file validation functions."""

    def test_is_valid_audio_file_with_supported_extension(self):
        """Should return True for supported extensions."""
        from utils import is_valid_audio_file
        assert is_valid_audio_file('/path/to/audio.mp3') is True
        assert is_valid_audio_file('/path/to/audio.wav') is True
        assert is_valid_audio_file('/path/to/audio.MP3') is True

    def test_is_valid_audio_file_with_unsupported_extension(self):
        """Should return False for unsupported extensions."""
        from utils import is_valid_audio_file
        assert is_valid_audio_file('/path/to/file.txt') is False
        assert is_valid_audio_file('/path/to/file.pdf') is False

    def test_validate_audio_file_raises_when_file_not_found(self, tmp_path):
        """Should raise FileNotFoundError for missing files."""
        from utils import validate_audio_file
        nonexistent = tmp_path / 'nonexistent.mp3'

        with pytest.raises(FileNotFoundError):
            validate_audio_file(str(nonexistent))

    def test_validate_audio_file_raises_when_not_a_file(self, tmp_path):
        """Should raise ValueError for directories."""
        from utils import validate_audio_file

        with pytest.raises(ValueError) as exc_info:
            validate_audio_file(str(tmp_path))

        assert 'Not a file' in str(exc_info.value)

    def test_validate_audio_file_raises_for_unsupported_type(self, tmp_path):
        """Should raise ValueError for unsupported file types."""
        from utils import validate_audio_file
        txt_file = tmp_path / 'test.txt'
        txt_file.write_text('content')

        with pytest.raises(ValueError) as exc_info:
            validate_audio_file(str(txt_file))

        assert 'Unsupported file type' in str(exc_info.value)

    def test_validate_audio_file_passes_for_valid_mp3(self, tmp_path):
        """Should return True for valid audio file."""
        from utils import validate_audio_file
        mp3_file = tmp_path / 'test.mp3'
        mp3_file.write_text('fake mp3 content')

        assert validate_audio_file(str(mp3_file)) is True


class TestURLValidation:
    """Tests for URL validation."""

    def test_is_valid_url_with_http(self):
        """Should accept HTTP URLs."""
        from utils import is_valid_url
        assert is_valid_url('http://example.com/audio.mp3') is True

    def test_is_valid_url_with_https(self):
        """Should accept HTTPS URLs."""
        from utils import is_valid_url
        assert is_valid_url('https://example.com/audio.mp3') is True

    def test_is_valid_url_rejects_ftp(self):
        """Should reject FTP URLs."""
        from utils import is_valid_url
        assert is_valid_url('ftp://example.com/audio.mp3') is False

    def test_is_valid_url_rejects_invalid_strings(self):
        """Should reject invalid URLs."""
        from utils import is_valid_url
        assert is_valid_url('not a url') is False
        assert is_valid_url('/local/path.mp3') is False


class TestFilenameSanitization:
    """Tests for filename sanitization."""

    def test_sanitize_filename_removes_special_chars(self):
        """Should remove special characters from filename."""
        from utils import sanitize_filename
        result = sanitize_filename('file@name#test.mp3')
        assert '@' not in result
        assert '#' not in result

    def test_sanitize_filename_replaces_spaces_with_underscores(self):
        """Should replace spaces with underscores."""
        from utils import sanitize_filename
        result = sanitize_filename('my audio file.mp3')
        assert ' ' not in result
        assert '_' in result

    def test_sanitize_filename_truncates_long_names(self):
        """Should truncate names over 100 characters."""
        from utils import sanitize_filename
        long_name = 'a' * 150 + '.mp3'
        result = sanitize_filename(long_name)
        assert len(result) <= 100


class TestAudioDownload:
    """Tests for audio downloading from URLs."""

    @patch('utils.requests.get')
    def test_download_audio_from_valid_url(self, mock_get, tmp_path):
        """Should download audio to temp location."""
        from utils import download_audio_from_url

        mock_response = Mock()
        mock_response.iter_content.return_value = [b'audio data']
        mock_response.headers = {'content-type': 'audio/mpeg'}
        mock_get.return_value = mock_response

        result = download_audio_from_url('https://example.com/audio.mp3', str(tmp_path))

        assert Path(result).exists()
        mock_get.assert_called_once_with('https://example.com/audio.mp3', stream=True, timeout=30)

    @patch('utils.requests.get')
    def test_download_audio_adds_extension_if_missing(self, mock_get, tmp_path):
        """Should add .mp3 extension if not present in URL."""
        from utils import download_audio_from_url

        mock_response = Mock()
        mock_response.iter_content.return_value = [b'audio data']
        mock_response.headers = {}
        mock_get.return_value = mock_response

        result = download_audio_from_url('https://example.com/audio', str(tmp_path))

        assert result.suffix == '.mp3'

    def test_download_audio_raises_for_invalid_url(self):
        """Should raise ValueError for invalid URLs."""
        from utils import download_audio_from_url

        with pytest.raises(ValueError) as exc_info:
            download_audio_from_url('not a valid url')

        assert 'Invalid URL' in str(exc_info.value)

    @patch('utils.requests.get')
    def test_download_audio_raises_on_http_error(self, mock_get):
        """Should propagate requests exceptions."""
        from utils import download_audio_from_url
        mock_get.side_effect = requests.RequestException('Connection failed')

        with pytest.raises(requests.RequestException):
            download_audio_from_url('https://example.com/audio.mp3')


class TestOutputPathGeneration:
    """Tests for output file path generation."""

    def test_get_output_path_uses_source_directory_by_default(self, tmp_path):
        """Should use source file's directory when no output directory set."""
        from utils import get_output_path

        source = tmp_path / 'source.mp3'
        source.write_text('content')

        result = get_output_path(str(source), '.txt')

        assert result.parent == tmp_path

    def test_get_output_path_uses_configured_directory(self, tmp_path):
        """Should use configured output directory when set."""
        from utils import get_output_path
        from config import set_output_directory

        source = tmp_path / 'source.mp3'
        source.write_text('content')

        output_dir = tmp_path / 'output'
        output_dir.mkdir()

        with pytest.MonkeyPatch.context() as mp:
            mp.setattr('config.SETTINGS_FILE', tmp_path / 'settings.json')
            set_output_directory(str(output_dir))

            result = get_output_path(str(source), '.txt')
            assert result.parent == output_dir

    def test_get_output_path_avoids_overwriting_existing(self, tmp_path):
        """Should add counter to avoid overwriting existing files."""
        from utils import get_output_path

        source = tmp_path / 'source.mp3'
        source.write_text('content')

        existing = tmp_path / 'source.txt'
        existing.write_text('existing')

        result = get_output_path(str(source), '.txt')

        assert result.name == 'source_1.txt'

    def test_get_output_path_url_source_uses_home_directory(self, tmp_path):
        """URL sources should use home directory, not temp directory."""
        from utils import get_output_path
        from pathlib import Path

        # Simulate a temp file path (like from transcribe_url)
        temp_file = tmp_path / 'temp' / 'downloaded.mp3'
        temp_file.parent.mkdir()
        temp_file.write_text('content')

        result = get_output_path(
            str(temp_file), '.txt', is_url_source=True
        )

        # Should use home directory, not temp directory
        assert result.parent == Path.home()
        # Name should start with 'transcription'
        assert result.name.startswith('transcription')


class TestTranscriptionFileWriting:
    """Tests for writing transcription output files."""

    def test_write_transcription_files_uses_same_base_name(self, tmp_path):
        """Output should use same base name as source, not _transcription suffix."""
        from utils import write_transcription_files

        source = tmp_path / 'audio.mp3'
        source.write_text('content')

        txt_path, md_path = write_transcription_files(
            'Test transcription',
            str(source)
        )

        assert txt_path.name == 'audio.txt'
        assert md_path.name == 'audio.md'

        txt_path, _ = write_transcription_files('Hello world', str(source))

        assert txt_path.exists()
        assert txt_path.read_text() == 'Hello world'

    def test_write_transcription_files_creates_md_with_metadata(self, tmp_path):
        """Should create .md file with headers and transcription."""
        from utils import write_transcription_files

        source = tmp_path / 'audio.mp3'
        source.write_text('content')

        metadata = {'source': 'test.mp3', 'date': '2024-01-01', 'model': 'base'}
        _, md_path = write_transcription_files('Hello world', str(source), metadata)

        content = md_path.read_text()
        assert '# Transcription' in content
        assert 'test.mp3' in content
        assert '2024-01-01' in content
        assert 'Hello world' in content

    def test_write_transcription_files_creates_md_without_metadata(self, tmp_path):
        """Should create .md file without metadata section when None."""
        from utils import write_transcription_files

        source = tmp_path / 'audio.mp3'
        source.write_text('content')

        _, md_path = write_transcription_files('Hello world', str(source), None)

        content = md_path.read_text()
        assert '# Transcription' in content
        assert 'Hello world' in content
