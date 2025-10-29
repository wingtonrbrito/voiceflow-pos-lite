# VoiceTask - AI-Powered Task Management System

A sophisticated voice-enabled task management system with natural language processing and multi-agent orchestration using LangGraph. This system enables hands-free task management through voice commands while providing a comprehensive visual interface.

## Features

### Core Capabilities
- **Voice Command Processing**: Natural language understanding with wake word detection ("Hey Task")
- **Multi-Agent System**: LangGraph orchestration for intelligent task routing
- **Real-time Dashboard**: Live task metrics and progress tracking
- **Smart Task Management**: Automated priority suggestions and deadline reminders
- **Advanced Analytics**: Task trends, completion rates, and productivity insights
- **Multi-modal Interface**: Voice, text, and visual controls

### Voice Commands Supported
- **Task Creation**: "Add task prepare presentation due tomorrow", "Create task buy groceries"
- **Task Management**: "Mark task as complete", "Update task deadline to next Friday"
- **Query**: "Show my pending tasks", "What tasks are overdue?"
- **Reports**: "Show today's completed tasks", "What's my productivity this week?"

## Architecture

### Multi-Agent System (LangGraph)
```
User Voice Input → Intent Parser Agent → Orchestrator → Domain Agents → Response Agent
                                              ↓
                                    ┌─────────┴──────────┐
                                    │                    │
                              Task Agent          Priority Agent
                                    │                    │
                              Report Agent      Reminder Agent
```

### Technology Stack
- **Frontend**: Streamlit with real-time updates
- **Voice Processing**: Web Speech API, Whisper API, pyttsx3
- **Agent Framework**: LangGraph, LangChain
- **Database**: SQLite with SQLAlchemy ORM
- **Deployment**: Docker & Docker Compose

## Installation

### Prerequisites
- Python 3.10+
- Node.js (for web speech features)
- Docker (optional, for containerized deployment)
- Microphone for voice input

### Local Setup

1. **Clone the repository**
```bash
git clone https://github.com/yourusername/voicetask.git
cd voicetask
```

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Set up environment variables**
```bash
cp .env.example .env
# Edit .env with your API keys
```

5. **Initialize database**
```bash
python database/init_db.py
```

6. **Run the application**
```bash
streamlit run app.py
```

The application will open at `http://localhost:8501`

### Docker Deployment

1. **Build and run with Docker Compose**
```bash
docker-compose up --build
```

2. **Access the application**
```
http://localhost:8501
```

## Usage Guide

### Voice Control

1. **Activate Voice Mode**
   - Click "Start Voice Control" button
   - Allow microphone access when prompted
   - Say "Hey Task" followed by your command

2. **Example Voice Workflows**
   ```
   You: "Hey Task, add task prepare quarterly report due Friday"
   System: "Task created. 'Prepare quarterly report' due on Friday. Task ID: TSK123"

   You: "Hey Task, show my pending tasks"
   System: "You have 5 pending tasks. Top priority: Prepare quarterly report"

   You: "Hey Task, what's my productivity this week?"
   System: "This week: 12 tasks completed, 85% completion rate"
   ```

### Manual Interface

1. **Create Task**
   - Navigate to Tasks → New Task
   - Enter task details
   - Set priority and deadline
   - Save task

2. **Manage Tasks**
   - Navigate to Tasks
   - Update task status
   - Edit task details
   - Set reminders

3. **View Analytics**
   - Navigate to Analytics
   - Select date range
   - View completion trends, priority distribution, and productivity metrics

## API Integration

### Using with OpenAI
```python
# Set in .env file
OPENAI_API_KEY=your_api_key_here
```

### Using with Anthropic Claude
```python
# Set in .env file
ANTHROPIC_API_KEY=your_api_key_here
```

## Development

### Project Structure
```
voicetask/
├── agents/              # LangGraph multi-agent system
│   ├── orchestrator.py  # Main workflow coordinator
│   ├── intent_parser.py # NLU for command understanding
│   ├── task_agent.py    # Task CRUD operations
│   ├── priority_agent.py
│   └── report_agent.py
├── voice/              # Voice processing modules
│   ├── recognition.py  # Speech-to-text
│   ├── synthesis.py    # Text-to-speech
│   └── commands.py     # Command patterns
├── database/           # Data layer
│   ├── models.py      # SQLAlchemy models
│   ├── operations.py  # CRUD operations
│   └── init_db.py    # Database seeding
├── components/        # UI components
│   ├── dashboard.py
│   ├── voice_interface.py
│   ├── task_view.py
│   └── analytics_view.py
├── app.py            # Main Streamlit application
└── tests/            # Test suite
```

### Running Tests
```bash
pytest tests/ -v
```

### Adding New Voice Commands

1. **Define pattern in `voice/commands.py`**
```python
NEW_PATTERN = [
    r"your\s+regex\s+pattern",
]
```

2. **Add intent in `CommandIntent` enum**
```python
class CommandIntent(Enum):
    YOUR_NEW_INTENT = "your_intent"
```

3. **Implement agent logic**
```python
def process_your_intent(self, state):
    # Your processing logic
    return state
```

## Configuration

### Voice Settings
```python
# .env file
WAKE_WORD=hey task          # Activation phrase
VOICE_BACKEND=google        # Options: google, whisper, web
TTS_BACKEND=pyttsx3         # Options: pyttsx3, openai, elevenlabs
```

### Database Configuration
```python
# For PostgreSQL (production)
DATABASE_URL=postgresql://user:password@localhost:5432/voicetask

# For SQLite (development)
DATABASE_URL=sqlite:///voicetask.db
```

## Performance Optimization

- **Voice Recognition**: Use Web Speech API for lowest latency
- **Database**: Index frequently queried fields
- **Caching**: Redis for session management (optional)
- **Async Operations**: WebSocket for real-time updates

## Security Considerations

- **API Keys**: Store securely in environment variables
- **Database**: Use parameterized queries (SQLAlchemy handles this)
- **Voice Data**: Process locally when possible
- **Authentication**: Implement user roles for production

## Troubleshooting

### Common Issues

1. **Microphone not detected**
   - Check browser permissions
   - Ensure microphone is connected
   - Try different browser (Chrome recommended)

2. **Voice commands not recognized**
   - Speak clearly after wake word
   - Check ambient noise levels
   - Calibrate microphone sensitivity

3. **Database errors**
   - Run `python database/init_db.py` to reset
   - Check file permissions for SQLite

## Contributing

1. Fork the repository
2. Create feature branch (`git checkout -b feature/AmazingFeature`)
3. Commit changes (`git commit -m 'Add AmazingFeature'`)
4. Push to branch (`git push origin feature/AmazingFeature`)
5. Open Pull Request

## License

This project is licensed under the MIT License - see the LICENSE file for details.

## Acknowledgments

- LangGraph for multi-agent orchestration
- Streamlit for the web interface
- OpenAI Whisper for speech recognition
- The open-source community

---

Built to showcase AI-powered task management through voice technology.