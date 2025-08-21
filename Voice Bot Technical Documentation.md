<img src="https://r2cdn.perplexity.ai/pplx-full-logo-primary-dark%402x.png" style="height:64px;margin-right:32px"/>

# Voice Bot Technical Documentation

## Project Overview

This is a real-time voice bot application that implements a continuous conversation loop using a 3-thread architecture. The system captures audio from a microphone, processes it through Voice Activity Detection (VAD), converts speech to text, generates intelligent responses using a large language model, and converts responses back to speech for audio output.

### Architecture Overview

- **Thread 1 (Main)**: Orchestrates the system and handles initialization/shutdown
- **Thread 2 (VAD Worker)**: Continuously processes audio frames for speech detection
- **Thread 3 (STT-TTS Worker)**: Handles speech-to-text, LLM processing, and text-to-speech conversion


### Data Flow

1. Audio capture → Circular buffer → VAD processing → Speech queue
2. Speech queue → STT → LLM → TTS → Audio output

***

## File Documentation

### `bot.py` - Core Voice Bot Implementation

**Purpose:** Main orchestrator class that manages the entire voice bot pipeline and coordinates all components through a multi-threaded architecture.

#### Key Classes

##### `VoiceBot`

**Purpose:** Central controller that manages the entire voice bot lifecycle and component coordination.

**Key Attributes:**

- `is_running`: Threading event to control bot operation
- `is_speaking`: Threading event to prevent speech interruption during TTS playback
- `speech_queue`: Thread-safe queue for passing detected speech between threads
- Component instances: AudioCapture, VADProcessor, SpeechToText, LLMClient, TextToSpeech

**Key Methods:**

##### `start()`

**Purpose:** Initialize and start the voice bot with all components and worker threads.
**Functionality:**

- Validates configuration
- Starts audio capture stream
- Creates and starts VAD and STT-TTS worker threads
- Maintains main event loop until shutdown
**Usage:** Called once to begin bot operation
**Parameters:** None
**Returns:** None
**Error Handling:** Catches KeyboardInterrupt and general exceptions, ensures cleanup


##### `stop()`

**Purpose:** Gracefully shutdown all components and threads.
**Functionality:**

- Clears running flag to signal threads to stop
- Stops audio capture
- Waits for worker threads to join with timeout
- Closes async event loop
**Usage:** Called during shutdown or cleanup
**Parameters:** None
**Returns:** None


##### `_vad_worker()`

**Purpose:** Worker thread that continuously processes audio frames for speech detection.
**Functionality:**

- Retrieves audio frames from circular buffer
- Processes frames through VAD
- Accumulates speech data and queues complete utterances
**Usage:** Runs in dedicated thread
**Parameters:** None (accesses instance attributes)
**Returns:** None
**Thread Safety:** Uses thread-safe circular buffer and queue operations


##### `_stt_tts_worker()`

**Purpose:** Worker thread handling speech-to-text, LLM processing, and text-to-speech.
**Functionality:**

- Dequeues speech data from speech queue
- Transcribes speech to text using STT
- Generates responses using LLM
- Converts responses to speech and plays audio
- Manages speaking state to prevent interruption
**Usage:** Runs in dedicated thread with async event loop
**Parameters:** None
**Returns:** None

**Dependencies:**

- Threading, queue, logging, asyncio (standard library)
- All internal component modules
- Config class for system settings

***

### `config.py` - System Configuration

**Purpose:** Centralized configuration management for all system parameters including audio settings, model paths, and API keys.

#### Key Classes

##### `Config`

**Purpose:** Static configuration container with validation capabilities.

**Key Attributes:**

- **Audio Settings**: SAMPLE_RATE (16000Hz), FRAME_DURATION (20ms), FRAME_SIZE
- **VAD Settings**: MIN_SPEECH_FRAMES (25), MIN_SILENCE_FRAMES (40)
- **Buffer Settings**: BUFFER_CAPACITY (5 seconds of audio)
- **Model Paths**: PIPER_MODEL, WHISPER_MODEL
- **LLM Settings**: GROQ_API_KEY, LLM_MODEL, SUMMARY_MODEL
- **Thread Control**: SPEECH_QUEUE_SIZE (5)


##### `validate()`

**Purpose:** Validate critical configuration parameters before system startup.
**Functionality:**

- Checks if Piper model file exists
- Verifies GROQ_API_KEY environment variable is set
**Usage:** Called during bot startup
**Parameters:** None (class method)
**Returns:** None
**Raises:** FileNotFoundError, ValueError for invalid configurations

**Dependencies:**

- os, pathlib (standard library)
- python-dotenv for environment variable loading

***

### `stt.py` - Speech-to-Text Processing

**Purpose:** Handles conversion of audio data to text using the Faster-Whisper model with optimized settings for real-time processing.

#### Key Classes

##### `SpeechToText`

**Purpose:** Wrapper for Faster-Whisper model with configuration optimized for voice bot usage.

**Functionality:**

- Initializes Whisper model with CPU inference and int8 quantization
- Provides simple interface for audio transcription


##### `__init__()`

**Purpose:** Initialize the Whisper model with optimized settings.
**Parameters:** None
**Model Configuration:**

- Device: CPU (for consistent performance)
- Compute type: int8 (for speed/memory efficiency)
- Model size: "base" (configurable)


##### `transcribe(audio_data: np.ndarray) → Optional[str]`

**Purpose:** Convert audio numpy array to text transcription.
**Functionality:**

- Processes audio through Whisper model
- Uses beam_size=1 for faster inference
- Disables VAD filter (handled separately)
- Concatenates all segments into single string
**Parameters:**
- `audio_data`: NumPy array containing audio samples
**Returns:** Transcribed text string or None on error
**Error Handling:** Logs errors and returns None on failure

**Dependencies:**

- faster-whisper for STT processing
- numpy for audio data handling
- Config for model settings

***

### `tts.py` - Text-to-Speech Processing

**Purpose:** Converts text to speech audio using Piper TTS engine and streams audio through in-memory processing to avoid file system conflicts.

#### Key Classes

##### `TextToSpeech`

**Purpose:** Manages text-to-speech conversion with in-memory audio streaming.

**Key Attributes:**

- `streamer`: AudioStreamer instance for playback
- `cleanup_manager`: TTSCleanupManager for resource management


##### `speak(text: str) → bool`

**Purpose:** Generate speech from text and play it through speakers.
**Functionality:**

- Creates temporary file for Piper output
- Generates speech using Piper subprocess
- Loads audio data into memory immediately
- Deletes temporary file to prevent locking issues
- Streams audio from memory buffer
- Waits for playback completion
**Parameters:**
- `text`: String to convert to speech
**Returns:** Boolean indicating success/failure
**Error Handling:** Comprehensive error handling with file cleanup


##### `_generate_speech(text: str, output_path: str) → bool`

**Purpose:** Generate speech audio file using Piper TTS engine.
**Functionality:**

- Executes Piper command-line tool as subprocess
- Passes text via stdin
- Outputs to specified WAV file
- Includes 10-second timeout for generation
**Parameters:**
- `text`: Input text to synthesize
- `output_path`: Path for temporary WAV file output
**Returns:** Boolean indicating generation success
**Subprocess Configuration:**
- Command: piper executable with model and output parameters
- Input: Text via stdin
- Timeout: 10 seconds
- Capture: stdout/stderr for error handling

**Dependencies:**

- subprocess for Piper execution
- tempfile for temporary file handling
- pathlib for file operations
- AudioStreamer for playback
- Config for model paths

***

### `vad.py` - Voice Activity Detection

**Purpose:** Implements Voice Activity Detection using WebRTC VAD to identify speech segments in continuous audio stream and accumulate complete utterances.

#### Key Classes

##### `VADProcessor`

**Purpose:** Processes audio frames to detect speech activity and accumulate complete utterances.

**Key Attributes:**

- `vad`: WebRTC VAD instance (aggressiveness mode 2)
- `speech_frames`: List accumulating detected speech audio
- `silence_count`: Counter for consecutive non-speech frames
- `speech_detected`: Flag indicating if speech has been detected in current utterance


##### `__init__()`

**Purpose:** Initialize WebRTC VAD with moderate aggressiveness.
**VAD Configuration:**

- Aggressiveness mode: 2 (balanced between sensitivity and false positives)


##### `reset_state()`

**Purpose:** Reset internal state for processing new speech detection cycle.
**Functionality:**

- Clears accumulated speech frames
- Resets silence counter
- Resets speech detection flag
**Usage:** Called after complete utterance is detected


##### `process_frame(frame: np.ndarray) → bool`

**Purpose:** Process single audio frame through VAD algorithm.
**Functionality:**

- Converts float32 audio to int16 format required by WebRTC VAD
- Returns speech/non-speech classification
**Parameters:**
- `frame`: NumPy array containing audio frame data
**Returns:** Boolean indicating if frame contains speech
**Audio Processing:** Converts from float32 (-1.0 to 1.0) to int16 (-32767 to 32767)


##### `accumulate_speech(frame: np.ndarray, is_speech: bool) → Optional[np.ndarray]`

**Purpose:** Accumulate speech frames and detect complete utterances based on speech/silence patterns.
**Functionality:**

- Extends speech_frames list when speech is detected
- Increments silence counter when no speech detected
- Detects complete utterances based on minimum speech duration and silence gap
- Returns complete utterance when criteria are met
**Parameters:**
- `frame`: Current audio frame
- `is_speech`: Speech detection result from process_frame
**Returns:** Complete speech utterance as NumPy array, or None if utterance incomplete
**Utterance Detection Criteria:**
- Minimum speech length: 25 frames (500ms)
- Minimum silence gap: 40 frames (800ms)

**Dependencies:**

- numpy for audio data handling
- webrtcvad for speech detection algorithm
- Config for timing parameters

***

### `capture.py` - Audio Capture and Buffering

**Purpose:** Manages real-time audio input capture and provides thread-safe circular buffering for continuous audio processing.

#### Key Classes

##### `CircularBuffer`

**Purpose:** Thread-safe circular buffer implementation for continuous audio data storage.

**Key Attributes:**

- `capacity`: Maximum buffer size in samples
- `buffer`: NumPy array storing audio data
- `head`: Write position pointer
- `tail`: Read position pointer
- `is_full`: Flag indicating buffer overflow state
- `lock`: Threading lock for thread safety


##### `put(item: Union[float, np.ndarray]) → None`

**Purpose:** Add audio data to the circular buffer.
**Functionality:**

- Handles both single samples and arrays
- Thread-safe operation with locking
- Overwrites oldest data when buffer is full
**Parameters:**
- `item`: Single audio sample or NumPy array of samples
**Thread Safety:** Uses threading.Lock for atomic operations


##### `get(count: int) → Optional[np.ndarray]`

**Purpose:** Retrieve specified number of audio samples from buffer.
**Functionality:**

- Returns None if insufficient data available
- Thread-safe extraction with locking
- Updates tail pointer and buffer state
**Parameters:**
- `count`: Number of samples to retrieve
**Returns:** NumPy array of audio samples or None
**Thread Safety:** Protected by lock, atomic read operation


##### `_has_data(count: int) → bool`

**Purpose:** Check if buffer contains sufficient data for requested read operation.
**Functionality:**

- Handles both full and partial buffer states
- Accounts for circular wraparound
**Parameters:**
- `count`: Number of samples requested
**Returns:** Boolean indicating data availability


##### `AudioCapture`

**Purpose:** Manages real-time audio input stream and feeds data to circular buffer.

**Key Attributes:**

- `buffer`: CircularBuffer instance for audio storage
- `stream`: SoundDevice InputStream object


##### `start()`

**Purpose:** Initialize and start audio input stream.
**Stream Configuration:**

- Sample rate: 16kHz (from Config)
- Block size: Frame size (320 samples for 20ms frames)
- Channels: 1 (mono)
- Data type: float32
- Callback: _callback method


##### `stop()`

**Purpose:** Stop audio stream and release resources.
**Functionality:**

- Stops stream
- Closes stream object
- Handles None stream gracefully


##### `_callback(indata, frames, time_info, status)`

**Purpose:** SoundDevice callback function for processing incoming audio.
**Functionality:**

- Converts multi-channel to mono if necessary
- Feeds audio data to circular buffer
**Parameters:**
- `indata`: Audio input data from SoundDevice
- `frames`: Number of frames in buffer
- `time_info`: Timing information (unused)
- `status`: Stream status (unused)

**Dependencies:**

- numpy for audio data arrays
- threading for thread safety
- sounddevice for audio input
- Config for audio parameters

***

### `audio_streamer.py` - Audio Output Streaming

**Purpose:** Handles in-memory audio streaming and playback using pygame to avoid file system locking issues during TTS output.

#### Key Classes

##### `AudioStreamer`

**Purpose:** Manages audio playback from memory buffers without temporary files.

**Key Attributes:**

- `lock`: Threading lock for thread-safe operations
- `current_stream`: Current BytesIO stream being played


##### `__init__()`

**Purpose:** Initialize pygame mixer and prepare for audio streaming.
**Mixer Configuration:**

- Frequency: 44.1kHz (standard audio frequency)
- Size: -16 (16-bit signed samples)
- Channels: 1 (mono)
- Buffer: 4096 samples


##### `_init_mixer()`

**Purpose:** Initialize pygame mixer with error handling.
**Error Handling:** Raises RuntimeError if mixer initialization fails

##### `stream_audio(audio_data: bytes) → bool`

**Purpose:** Stream audio data from memory buffer.
**Functionality:**

- Stops any current playback
- Creates BytesIO stream from audio data
- Loads and plays audio through pygame mixer
- Thread-safe operation
**Parameters:**
- `audio_data`: Raw audio bytes (WAV format)
**Returns:** Boolean indicating streaming success
**Thread Safety:** Protected by lock


##### `_stop_current()`

**Purpose:** Stop current audio playback and clean up resources.
**Functionality:**

- Stops pygame mixer music
- Closes current BytesIO stream
- Resets current_stream reference


##### `wait_until_finished(timeout: float = 10.0) → bool`

**Purpose:** Block until current audio playback completes or timeout occurs.
**Functionality:**

- Polls mixer busy state with 100ms intervals
- Returns early on completion
- Times out after specified duration
**Parameters:**
- `timeout`: Maximum wait time in seconds (default 10.0)
**Returns:** Boolean indicating successful completion vs. timeout


##### `cleanup()`

**Purpose:** Release all audio resources and quit pygame mixer.
**Functionality:**

- Stops current playback
- Quits pygame mixer
- Thread-safe cleanup

**Dependencies:**

- io for BytesIO memory streams
- pygame for audio playback
- threading for thread safety
- time for timeout handling

***

### `main.py` - Application Entry Point

**Purpose:** Application entry point that configures logging and starts the voice bot with proper error handling and cleanup.

#### Key Functionality

##### Main Execution Block

**Purpose:** Initialize and run the voice bot application.
**Functionality:**

- Configures logging with timestamp, name, level, and message format
- Creates VoiceBot instance
- Starts bot with KeyboardInterrupt handling
- Ensures proper cleanup on shutdown

**Logging Configuration:**

- Level: INFO
- Format: Timestamp - Logger Name - Level - Message
- Output: Console

**Error Handling:**

- Catches KeyboardInterrupt for graceful shutdown
- Ensures stop() is called in finally block

**Dependencies:**

- VoiceBot from deepseek package
- logging for system logging

***

## AI Models \& Integration

### Voice Activity Detection (VAD)

- **Provider:** WebRTC (Google)
- **Model:** WebRTC VAD Algorithm
- **Purpose:** Real-time speech detection in audio stream
- **Integration:** Processes 20ms audio frames in dedicated VAD worker thread
- **Configuration:** Aggressiveness mode 2 (balanced sensitivity)


### Speech-to-Text (STT)

- **Provider:** OpenAI (via faster-whisper)
- **Model:** Whisper Base
- **Purpose:** Convert speech audio to text transcription
- **Integration:** Processes accumulated speech utterances from VAD
- **Configuration:**
    - Device: CPU
    - Compute type: int8 (quantized for speed)
    - Beam size: 1 (fast inference)
    - Language: English
    - VAD filter: Disabled (using separate VAD)


### Large Language Model (LLM)

- **Provider:** Ollama
- **Model:** Gemma3
- **Purpose:** Generate intelligent conversational responses
- **Integration:** Async API calls from STT-TTS worker thread
- **Configuration:** Uses async event loop for non-blocking operation


### Text-to-Speech (TTS)

- **Provider:** Piper
- **Model:** en_US-lessac-medium.onnx
- **Purpose:** Convert response text to natural speech audio
- **Integration:** Command-line subprocess execution with temporary file generation
- **Configuration:**
    - Voice: US English, Lessac voice, medium quality
    - Output format: WAV
    - Processing: Subprocess with 10-second timeout

***

## System Integration \& Data Flow

### Threading Architecture

1. **Main Thread:** System orchestration, initialization, and event loop
2. **VAD Worker Thread:** Continuous audio processing and speech detection
3. **STT-TTS Worker Thread:** Speech recognition, LLM interaction, and speech synthesis

### Data Flow Pipeline

1. **Audio Capture:** Microphone → SoundDevice → Circular Buffer
2. **Speech Detection:** Circular Buffer → VAD Processing → Speech Accumulation
3. **Speech Recognition:** Complete Utterances → Speech Queue → STT Processing
4. **Response Generation:** Transcribed Text → LLM → Response Text
5. **Speech Synthesis:** Response Text → Piper TTS → Audio Streaming
6. **Audio Output:** Memory Buffer → pygame Mixer → Speakers

### Synchronization Mechanisms

- **Threading Events:** Control system state and prevent TTS interruption
- **Thread-Safe Queues:** Pass speech data between worker threads
- **Circular Buffer:** Continuous audio storage with thread-safe access
- **Locks:** Protect audio streaming operations and cleanup

***

## Code Limitations

### Performance Limitations

1. **CPU-Only Processing:** All models run on CPU, limiting real-time performance
2. **Single Conversation Context:** No conversation history or context retention
3. **Sequential Processing:** STT, LLM, and TTS run sequentially, increasing response latency
4. **Blocking TTS:** System cannot process new speech during TTS playback

### Scalability Limitations

1. **Single User:** Designed for one-to-one conversations only
2. **Fixed Buffer Sizes:** Circular buffer and speech queue have fixed capacities
3. **No Concurrent Sessions:** Cannot handle multiple simultaneous conversations
4. **Memory Accumulation:** Speech frames accumulate in memory without bounds checking

### Robustness Limitations

1. **Limited Error Recovery:** Component failures may cause system shutdown
2. **Dependency Fragility:** Relies on external executables (Piper) and services (Ollama)
3. **No Graceful Degradation:** System fails completely if any component is unavailable
4. **Timeout Handling:** Limited timeout mechanisms for long-running operations

### Integration Limitations

1. **Platform Dependency:** Piper executable path requires platform-specific configuration
2. **Audio Device Assumptions:** Assumes standard microphone/speaker availability
3. **Network Dependency:** Requires stable connection for LLM API calls
4. **File System Access:** Temporary file creation required for TTS processing

### Configuration Limitations

1. **Hard-Coded Parameters:** Many timing and buffer parameters are not runtime-configurable
2. **Limited Model Options:** STT and TTS models are fixed at startup
3. **No Dynamic Adjustment:** VAD sensitivity and other parameters cannot be adjusted during runtime
4. **Environment Dependency:** Requires specific environment variables and file paths

### Audio Processing Limitations

1. **Fixed Sample Rate:** 16kHz sample rate may not be optimal for all use cases
2. **Mono Audio Only:** No stereo or multi-channel audio support
3. **No Noise Suppression:** Relies solely on VAD without additional noise filtering
4. **Limited Audio Formats:** TTS output limited to WAV format through temporary files
