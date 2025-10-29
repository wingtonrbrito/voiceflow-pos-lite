"""Voice control interface component."""

import streamlit as st
import streamlit.components.v1 as components
from datetime import datetime
import time
import pandas as pd

class VoiceInterface:
    """Voice control interface for the Task Manager system."""

    def __init__(self, orchestrator, db_session):
        """Initialize voice interface."""
        self.orchestrator = orchestrator
        self.db_session = db_session

    def render(self):
        """Render the voice interface."""
        st.markdown("## 🎤 Voice Control Center")

        # Voice control toggle
        col1, col2, col3 = st.columns([1, 2, 1])

        with col2:
            # Voice activation button
            if st.button(
                "🎤 Start Voice Control" if not st.session_state.voice_active else "🔴 Stop Voice Control",
                use_container_width=True,
                type="primary"
            ):
                st.session_state.voice_active = not st.session_state.voice_active

                if st.session_state.voice_active:
                    st.success("Voice control activated! Say 'Hey Flow' followed by your command.")
                    # In production, start voice recognition here
                else:
                    st.info("Voice control deactivated.")

        # Web Speech API Integration (for browser-based voice input)
        if st.session_state.voice_active:
            self._render_web_speech_interface()

        # Manual command input
        st.markdown("### 💬 Manual Command Input")
        col1, col2 = st.columns([4, 1])

        with col1:
            command = st.text_input(
                "Enter command",
                placeholder="e.g., 'sell 2 lattes to John' or 'check task_list for coffee'",
                key="manual_command"
            )

        with col2:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("Send", type="primary", use_container_width=True):
                if command:
                    self._process_command(command)
                    st.rerun()

        # Command examples
        st.markdown("### 📝 Command Examples")
        self._render_command_examples()

        # Command history
        st.markdown("### 📜 Command History")
        self._render_command_history()

    def _render_web_speech_interface(self):
        """Render Web Speech API interface."""
        html_code = """
        <div id="speech-container" style="padding: 20px; background: linear-gradient(135deg, #667eea 0%, #764ba2 100%); border-radius: 10px; color: white;">
            <div style="text-align: center;">
                <h3>🎤 Voice Recognition Active</h3>
                <p>Say "Hey Flow" followed by your command</p>
                <div id="speech-status" style="margin: 20px 0;">
                    <span id="status-icon" style="font-size: 48px;">🎤</span>
                    <p id="status-text" style="margin-top: 10px;">Listening...</p>
                </div>
                <div id="transcript-display" style="background: rgba(255,255,255,0.1); padding: 10px; border-radius: 5px; min-height: 50px; margin-top: 20px;">
                    <p id="interim-transcript" style="color: rgba(255,255,255,0.7); font-style: italic;"></p>
                    <p id="final-transcript" style="color: white; font-weight: bold;"></p>
                </div>
            </div>
        </div>

        <script>
        (function() {
            if (!('webkitSpeechRecognition' in window) && !('SpeechRecognition' in window)) {
                document.getElementById('status-text').innerText = 'Speech recognition not supported';
                return;
            }

            const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            const recognition = new SpeechRecognition();

            recognition.continuous = true;
            recognition.interimResults = true;
            recognition.lang = 'en-US';

            recognition.onstart = function() {
                document.getElementById('status-icon').innerText = '🔴';
                document.getElementById('status-text').innerText = 'Listening...';
            };

            recognition.onresult = function(event) {
                let interim_transcript = '';
                let final_transcript = '';

                for (let i = event.resultIndex; i < event.results.length; ++i) {
                    if (event.results[i].isFinal) {
                        final_transcript += event.results[i][0].transcript;
                    } else {
                        interim_transcript += event.results[i][0].transcript;
                    }
                }

                document.getElementById('interim-transcript').innerText = interim_transcript;

                if (final_transcript) {
                    document.getElementById('final-transcript').innerText = final_transcript;

                    // Check for wake word
                    const lowerTranscript = final_transcript.toLowerCase();
                    if (lowerTranscript.includes('hey flow')) {
                        const command = lowerTranscript.split('hey flow')[1].trim();
                        if (command) {
                            // Send command to Streamlit
                            window.parent.postMessage({
                                type: 'voice_command',
                                command: command
                            }, '*');
                        }
                    }
                }
            };

            recognition.onerror = function(event) {
                document.getElementById('status-icon').innerText = '⚠️';
                document.getElementById('status-text').innerText = 'Error: ' + event.error;

                // Restart after error
                setTimeout(() => {
                    recognition.start();
                }, 1000);
            };

            recognition.onend = function() {
                document.getElementById('status-icon').innerText = '🎤';
                document.getElementById('status-text').innerText = 'Restarting...';

                // Restart recognition
                setTimeout(() => {
                    recognition.start();
                }, 500);
            };

            // Start recognition
            recognition.start();
        })();
        </script>
        """

        components.html(html_code, height=300)

    def _render_command_examples(self):
        """Render command examples."""
        examples = {
            "Tasks": [
                "sell 2 lattes to John",
                "ring up 3 cookies",
                "charge table 5 for 2 cappuccinos",
                "add 2 muffins to the order"
            ],
            "Task List": [
                "check task_list for coffee",
                "how many cookies do we have",
                "add 50 coffee beans to task_list",
                "show task_list status"
            ],
            "Reports": [
                "show today's completions",
                "what's our best selling item",
                "revenue today",
                "show me the top tasks"
            ],
            "Task Management": [
                "add new task smoothie at 6.99",
                "create task iced tea for 3.50"
            ]
        }

        cols = st.columns(len(examples))
        for col, (category, commands) in zip(cols, examples.items()):
            with col:
                st.markdown(f"**{category}**")
                for cmd in commands:
                    st.caption(f"• {cmd}")

    def _render_command_history(self):
        """Render command history."""
        if st.session_state.command_history:
            # Convert to dataframe
            history_data = []
            for item in st.session_state.command_history[-10:]:  # Last 10 commands
                history_data.append({
                    "Time": item["timestamp"].strftime("%H:%M:%S"),
                    "Type": "🎤" if item["type"] == "voice" else "⌨️",
                    "Command": item["command"],
                    "Status": "✅" if item.get("result", {}).get("success") else "❌",
                    "Response": item.get("result", {}).get("response", "")[:50] + "..."
                })

            df = pd.DataFrame(history_data)
            st.dataframe(df, use_container_width=True, hide_index=True)
        else:
            st.info("No commands processed yet. Try saying or typing a command!")

    def _process_command(self, command: str):
        """Process a command through the orchestrator."""
        # Add to history
        st.session_state.command_history.append({
            "timestamp": datetime.now(),
            "command": command,
            "type": "manual"
        })

        # Process through orchestrator
        with st.spinner(f"Processing: {command}"):
            result = self.orchestrator.process_command(command)

        # Update history with result
        st.session_state.command_history[-1]["result"] = result

        # Show result
        if result["success"]:
            st.success(result.get("response", "Command processed successfully"))

            # Show additional details if available
            if result.get("completion_id"):
                st.info(f"Transaction ID: {result['completion_id']}")
        else:
            st.error(result.get("response", "Command failed"))

        # Play voice feedback (in production)
        if result.get("voice_feedback"):
            st.info(f"🔊 Voice Response: {result['voice_feedback']}")