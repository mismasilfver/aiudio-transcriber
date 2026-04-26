"""Streamlit UI for AIudio Transcriber."""

import logging
import sys
from pathlib import Path

import streamlit as st

# Add app directory to path for imports
sys.path.insert(0, str(Path(__file__).parent))

from config import WHISPER_MODELS, DEFAULT_WHISPER_MODEL, set_output_directory, get_output_directory
from transcriber_engine import TranscriberEngine

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Page configuration - Light theme enforced
st.set_page_config(
    page_title='AIudio Transcriber',
    page_icon='🎙️',
    layout='wide',
)

# Initialize session state
if 'engine' not in st.session_state:
    st.session_state.engine = None
if 'transcription_result' not in st.session_state:
    st.session_state.transcription_result = None
if 'summary' not in st.session_state:
    st.session_state.summary = None
if 'ollama_running' not in st.session_state:
    st.session_state.ollama_running = False

# Sidebar controls
with st.sidebar:
    st.title('🎙️ AIudio Transcriber')
    st.markdown('---')

    # Ollama controls
    st.subheader('Ollama Server')

    col1, col2 = st.columns(2)
    with col1:
        if st.button('▶️ Start', use_container_width=True):
            try:
                if st.session_state.engine is None:
                    st.session_state.engine = TranscriberEngine()
                started = st.session_state.engine.start_ollama()
                if started:
                    st.session_state.ollama_running = True
                    st.success('Ollama started!')
                else:
                    st.info('Ollama already running')
            except RuntimeError as e:
                st.error(str(e))

    with col2:
        if st.button('⏹️ Stop', use_container_width=True):
            if st.session_state.engine:
                st.session_state.engine.stop_ollama()
                st.session_state.ollama_running = False
                st.info('Ollama stopped')

    # Model selection
    st.markdown('---')
    st.subheader('Model Selection')

    whisper_model = st.selectbox(
        'Whisper Model',
        options=WHISPER_MODELS,
        index=WHISPER_MODELS.index(DEFAULT_WHISPER_MODEL),
        help='Larger models are more accurate but slower'
    )

    st.markdown('---')
    st.subheader('Output Settings')

    current_output = get_output_directory()
    if current_output:
        st.text(f'Current: {current_output}')
    else:
        st.text('Current: Same as source file')

    output_dir = st.text_input(
        'Output Directory (optional)',
        value=str(current_output) if current_output else '',
        placeholder='Leave empty for source directory'
    )

    if st.button('Save Output Setting'):
        if output_dir.strip():
            set_output_directory(output_dir.strip())
            st.success(f'Saved: {output_dir}')
        else:
            set_output_directory(None)
            st.success('Using source directory')

    st.markdown('---')
    st.caption('Runs fully locally with faster-whisper and Ollama')

# Main content area
st.title('Audio Transcription')

# Input method selection
input_method = st.radio(
    'Select input method:',
    ['Upload File', 'From URL'],
    horizontal=True
)

audio_source = None
source_label = None

if input_method == 'Upload File':
    uploaded_file = st.file_uploader(
        'Choose an audio file',
        type=['mp3', 'mp4', 'wav', 'm4a', 'ogg', 'flac', 'webm', 'mka'],
        help='Supports: MP3, MP4, WAV, M4A, OGG, FLAC, WEBM, MKA'
    )
    if uploaded_file:
        import tempfile
        temp_path = Path(tempfile.gettempdir()) / uploaded_file.name
        with open(temp_path, 'wb') as f:
            f.write(uploaded_file.getvalue())
        audio_source = str(temp_path)
        source_label = uploaded_file.name

else:
    url = st.text_input(
        'Audio URL',
        placeholder='https://example.com/audio.mp3'
    )
    if url:
        audio_source = url
        source_label = url

# Transcription button
if audio_source and st.button('🎙️ Transcribe', type='primary', use_container_width=True):
    progress_bar = st.progress(0, text='Initializing...')

    try:
        # Initialize or update engine
        if st.session_state.engine is None:
            st.session_state.engine = TranscriberEngine(model_size=whisper_model)
        else:
            st.session_state.engine.model_size = whisper_model

        progress_bar.progress(25, text='Loading Whisper model...')

        # Transcribe
        if input_method == 'Upload File':
            result = st.session_state.engine.transcribe_file(audio_source)
        else:
            progress_bar.progress(30, text='Downloading audio...')
            result = st.session_state.engine.transcribe_url(audio_source)

        progress_bar.progress(75, text='Saving files...')

        # Save outputs
        is_url = input_method == 'From URL'

        # For URL sources, check for existing files
        allow_overwrite = False
        if is_url:
            from pathlib import Path
            from utils import get_output_path

            temp_path = result.get('temp_path')
            txt_path = get_output_path(temp_path, '.txt', is_url_source=True)
            if txt_path.exists():
                allow_overwrite = st.checkbox(
                    'Overwrite existing transcription files',
                    value=False,
                    key='overwrite_checkbox'
                )

        # Determine source path for naming
        if is_url:
            source_path = result.get('temp_path', audio_source)
        else:
            source_path = audio_source

        output = st.session_state.engine.save_transcription(
            result,
            source_path,
            is_url_source=is_url,
            allow_overwrite=allow_overwrite,
            generate_summary=False
        )

        # Clean up temp file for URL sources
        if is_url and 'temp_path' in result:
            from pathlib import Path
            try:
                Path(result['temp_path']).unlink(missing_ok=True)
            except Exception as e:
                logger.warning(f'Failed to cleanup temp file: {e}')

        st.session_state.transcription_result = result
        st.session_state.summary = None

        progress_bar.progress(100, text='Complete!')
        progress_bar.empty()

        st.success(f'Files saved:\n- {output["txt_path"]}\n- {output["md_path"]}')

    except Exception as e:
        progress_bar.empty()
        st.error(f'Error: {str(e)}')
        logger.exception('Transcription failed')

# Display results
if st.session_state.transcription_result:
    st.markdown('---')
    st.subheader('Transcription')

    with st.expander('Show full transcription', expanded=True):
        st.text_area(
            'Text',
            value=st.session_state.transcription_result['text'],
            height=300,
            label_visibility='collapsed'
        )

    # Summary section
    st.markdown('---')
    st.subheader('Summary')

    if st.session_state.summary:
        st.markdown(st.session_state.summary)
    else:
        if st.button('✨ Generate Summary', use_container_width=True):
            if not st.session_state.ollama_running:
                st.warning('Please start Ollama server first')
            else:
                with st.spinner('Generating summary...'):
                    try:
                        summary = st.session_state.engine.generate_summary(
                            st.session_state.transcription_result['text']
                        )
                        st.session_state.summary = summary
                        st.rerun()
                    except Exception as e:
                        st.error(f'Summary failed: {str(e)}')

# Footer
st.markdown('---')
st.caption('Built with faster-whisper + Ollama (gemma4:e4b) + Streamlit')
