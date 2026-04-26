# AIudio Transcriber

A fully local multilingual audio transcription application powered by faster-whisper for transcription and Ollama (gemma4:e4b) for summarization.

## Features

- 🎙️ **Local Transcription**: Uses faster-whisper (CTranslate2-based) - 4x faster than standard Whisper
- 🚀 **Apple Silicon Optimized**: Configured for M1/M2/M3 with int8 quantization for maximum performance
- 🌐 **Multilingual**: Transcribes mixed-language audio (e.g., English + Thai podcasts)
- 🔒 **Privacy First**: All processing happens locally on your machine
- 📁 **Flexible Input**: Upload files or provide URLs (MP3, MP4, WAV, M4A, OGG, FLAC, WEBM, MKA)
- 📝 **Dual Output**: Saves transcriptions as both .txt and .md files
- ✨ **AI Summaries**: Generate summaries using local gemma4:e4b model via Ollama
- 🎛️ **Model Selection**: Choose from tiny, base, small, medium, large, large-v3 Whisper models
- 📂 **Configurable Output**: Save to source directory or custom location

## Requirements

- Python 3.8+
- ffmpeg installed (required by faster-whisper):
  - macOS: `brew install ffmpeg`
  - Ubuntu/Debian: `sudo apt-get install ffmpeg`
- Ollama installed (https://ollama.com)
- gemma4:e4b model pulled: `ollama pull gemma4:e4b`

## Installation

1. Clone or download this repository
2. Create and activate virtual environment:
   ```bash
   python -m venv venv
   source venv/bin/activate  # On Windows: venv\Scripts\activate
   ```
3. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

## Usage

1. Start the Streamlit app:
   ```bash
   cd app
   streamlit run app.py
   ```

2. In the sidebar:
   - Click "▶️ Start" to launch Ollama server (required for summaries)
   - Select your preferred Whisper model:
     - `base` - Fast, good for most uses (default)
     - `medium` - Better accuracy, 2x slower
     - `large-v3` - Best accuracy, 4x slower (recommended for proper nouns/names)
   - Optionally set a custom output directory

3. Upload an audio file or provide a URL, then click "🎙️ Transcribe"

4. View the transcription and optionally generate a summary

## Project Structure

```
.
├── app/
│   ├── app.py                 # Streamlit UI
│   ├── transcriber_engine.py  # Core transcription logic
│   ├── config.py              # Settings and constants
│   ├── utils.py               # File handling utilities
│   └── tests/
│       ├── unit/
│       │   ├── test_transcriber_engine.py
│       │   ├── test_config.py
│       │   └── test_utils.py
│       └── conftest.py        # Test fixtures
├── .streamlit/
│   └── config.toml            # Telemetry disabled, light theme
├── .aiudio/                   # User settings directory
├── requirements.txt
└── README.md
```

## Architecture

- **TranscriberEngine**: Central abstraction with lazy initialization
  - `_whisper_model`: Loaded on first transcription
  - `_ollama_process`: Managed via start_ollama()/stop_ollama()
- **TDD Approach**: All features tested with mocked dependencies
- **DAMP Tests**: Descriptive, Accessible, Minimal, Precise

## Configuration

User settings stored in `~/.aiudio/settings.json`:
- `output_directory`: Custom save location (null = same as source)

## Development

Install development dependencies:
```bash
pip install -r requirements-dev.txt
```

Run tests:
```bash
pytest app/tests/ -v
```

Run linters:
```bash
flake8 app/
black app/ --check
isort app/ --check-only
mypy app/
```

Format code:
```bash
black app/
isort app/
```

## Security & Privacy

- No telemetry (see `.streamlit/config.toml`)
- No cloud API calls for transcription
- Input validation for file types and URLs
- Temporary files cleaned up after processing

## License

MIT
