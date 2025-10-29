"""Voice recognition module using multiple backends."""

import os
import io
import time
import queue
import threading
import numpy as np
import speech_recognition as sr
from typing import Optional, Callable, Dict, Any
import logging

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VoiceRecognitionService:
    """Handle voice recognition with multiple backend options."""

    def __init__(self, backend: str = "google", wake_word: str = "hey flow"):
        """
        Initialize voice recognition service.

        Args:
            backend: Recognition backend ('google', 'whisper', 'web')
            wake_word: Wake word to activate voice commands
        """
        self.backend = backend
        self.wake_word = wake_word.lower()
        self.recognizer = sr.Recognizer()
        self.microphone = sr.Microphone()

        # Adjust for ambient noise
        with self.microphone as source:
            logger.info("Adjusting for ambient noise...")
            self.recognizer.adjust_for_ambient_noise(source, duration=1)

        # Threading control
        self.listening = False
        self.processing_queue = queue.Queue()
        self.callback = None

    def listen_once(self, timeout: Optional[int] = None) -> Optional[str]:
        """
        Listen for a single voice command.

        Args:
            timeout: Maximum time to wait for speech

        Returns:
            Recognized text or None if failed
        """
        try:
            with self.microphone as source:
                logger.info("Listening for voice command...")

                # Listen for audio with optional timeout
                if timeout:
                    audio = self.recognizer.listen(source, timeout=timeout)
                else:
                    audio = self.recognizer.listen(source)

                # Process audio based on backend
                text = self._recognize_speech(audio)

                if text:
                    logger.info(f"Recognized: {text}")
                    return text
                else:
                    logger.warning("Could not understand audio")
                    return None

        except sr.WaitTimeoutError:
            logger.info("No speech detected within timeout period")
            return None
        except Exception as e:
            logger.error(f"Error in listen_once: {e}")
            return None

    def _recognize_speech(self, audio) -> Optional[str]:
        """
        Recognize speech using selected backend.

        Args:
            audio: Audio data from speech_recognition

        Returns:
            Recognized text or None
        """
        try:
            if self.backend == "google":
                # Use Google Speech Recognition
                return self.recognizer.recognize_google(audio)

            elif self.backend == "whisper":
                # Use OpenAI Whisper (requires API key)
                api_key = os.getenv("OPENAI_API_KEY")
                if api_key:
                    return self.recognizer.recognize_whisper_api(audio, api_key=api_key)
                else:
                    logger.warning("OpenAI API key not found, falling back to Google")
                    return self.recognizer.recognize_google(audio)

            else:
                # Default to Google
                return self.recognizer.recognize_google(audio)

        except sr.UnknownValueError:
            return None
        except sr.RequestError as e:
            logger.error(f"Recognition service error: {e}")
            return None

    def start_continuous_listening(self, callback: Callable[[str], None]):
        """
        Start continuous listening in background thread.

        Args:
            callback: Function to call with recognized text
        """
        self.callback = callback
        self.listening = True

        # Start background thread
        thread = threading.Thread(target=self._continuous_listen_worker, daemon=True)
        thread.start()

        logger.info("Started continuous listening...")

    def _continuous_listen_worker(self):
        """Background worker for continuous listening."""
        with self.microphone as source:
            while self.listening:
                try:
                    # Listen for audio with short timeout
                    audio = self.recognizer.listen(source, timeout=1, phrase_time_limit=5)

                    # Add to processing queue
                    self.processing_queue.put(audio)

                    # Process in separate thread to avoid blocking
                    threading.Thread(target=self._process_audio_from_queue, daemon=True).start()

                except sr.WaitTimeoutError:
                    continue
                except Exception as e:
                    logger.error(f"Error in continuous listening: {e}")

    def _process_audio_from_queue(self):
        """Process audio from the queue."""
        try:
            audio = self.processing_queue.get(timeout=1)
            text = self._recognize_speech(audio)

            if text and self.callback:
                # Check for wake word if configured
                if self.wake_word:
                    text_lower = text.lower()
                    if text_lower.startswith(self.wake_word):
                        # Remove wake word from command
                        command = text[len(self.wake_word):].strip()
                        if command:
                            self.callback(command)
                        else:
                            logger.info("Wake word detected but no command followed")
                else:
                    # No wake word, process all recognized text
                    self.callback(text)

        except queue.Empty:
            pass
        except Exception as e:
            logger.error(f"Error processing audio: {e}")

    def stop_continuous_listening(self):
        """Stop continuous listening."""
        self.listening = False
        logger.info("Stopped continuous listening")

    def calibrate_silence(self, duration: int = 3):
        """
        Calibrate for ambient noise level.

        Args:
            duration: Duration in seconds to sample ambient noise
        """
        with self.microphone as source:
            logger.info(f"Calibrating for {duration} seconds of silence...")
            self.recognizer.adjust_for_ambient_noise(source, duration=duration)
            logger.info("Calibration complete")

class WebSpeechAPI:
    """
    Web-based speech recognition for Streamlit integration.
    Uses browser's Web Speech API through Streamlit components.
    """

    def __init__(self):
        self.is_listening = False
        self.last_transcript = ""

    def get_js_code(self) -> str:
        """Get JavaScript code for Web Speech API."""
        return """
        <script>
        var recognition = null;
        var isListening = false;

        function initSpeechRecognition() {
            if (!('webkitSpeechRecognition' in window)) {
                console.error('Web Speech API not supported');
                return;
            }

            recognition = new webkitSpeechRecognition();
            recognition.continuous = true;
            recognition.interimResults = true;
            recognition.lang = 'en-US';

            recognition.onstart = function() {
                isListening = true;
                console.log('Speech recognition started');
            };

            recognition.onresult = function(event) {
                var final_transcript = '';
                var interim_transcript = '';

                for (var i = event.resultIndex; i < event.results.length; ++i) {
                    if (event.results[i].isFinal) {
                        final_transcript += event.results[i][0].transcript;
                    } else {
                        interim_transcript += event.results[i][0].transcript;
                    }
                }

                if (final_transcript) {
                    // Send to Python backend
                    window.parent.postMessage({
                        type: 'speech_result',
                        transcript: final_transcript
                    }, '*');
                }

                // Update UI with interim results
                document.getElementById('interim-text').innerText = interim_transcript;
            };

            recognition.onerror = function(event) {
                console.error('Speech recognition error:', event.error);
                isListening = false;
            };

            recognition.onend = function() {
                isListening = false;
                console.log('Speech recognition ended');

                // Restart if still enabled
                if (document.getElementById('voice-toggle').checked) {
                    setTimeout(startListening, 100);
                }
            };
        }

        function startListening() {
            if (recognition && !isListening) {
                recognition.start();
            }
        }

        function stopListening() {
            if (recognition && isListening) {
                recognition.stop();
            }
        }

        function toggleVoice() {
            var toggle = document.getElementById('voice-toggle');
            if (toggle.checked) {
                startListening();
            } else {
                stopListening();
            }
        }

        // Initialize on page load
        document.addEventListener('DOMContentLoaded', initSpeechRecognition);
        </script>
        """

    def get_html_interface(self) -> str:
        """Get HTML interface for voice control."""
        return """
        <div style="padding: 10px; background-color: #f0f0f0; border-radius: 5px;">
            <div style="display: flex; align-items: center; gap: 10px;">
                <label for="voice-toggle" style="font-weight: bold;">Voice Control:</label>
                <input type="checkbox" id="voice-toggle" onchange="toggleVoice()" />
                <span id="status-indicator" style="width: 10px; height: 10px; border-radius: 50%; background-color: #ccc;"></span>
                <span id="status-text">Ready</span>
            </div>
            <div style="margin-top: 10px;">
                <div style="font-size: 0.9em; color: #666;">Listening for:</div>
                <div id="interim-text" style="font-style: italic; color: #888; min-height: 20px;"></div>
            </div>
        </div>
        """

# Convenience functions
def create_voice_service(backend: str = "google", wake_word: str = "hey flow") -> VoiceRecognitionService:
    """Create and configure voice recognition service."""
    service = VoiceRecognitionService(backend=backend, wake_word=wake_word)
    service.calibrate_silence(duration=2)
    return service

def test_voice_recognition():
    """Test voice recognition with a single command."""
    service = create_voice_service()

    print("Say something (you have 5 seconds)...")
    text = service.listen_once(timeout=5)

    if text:
        print(f"You said: {text}")
    else:
        print("Could not recognize speech")

if __name__ == "__main__":
    test_voice_recognition()