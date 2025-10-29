"""Database models for VoiceTask system."""

from datetime import datetime
from sqlalchemy import create_engine, Column, Integer, String, Float, DateTime, ForeignKey, Text, Boolean
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import relationship, sessionmaker
from sqlalchemy.sql import func

Base = declarative_base()

class Task(Base):
    """Task model for task management."""
    __tablename__ = 'tasks'

    id = Column(Integer, primary_key=True)
    title = Column(String(200), nullable=False)
    description = Column(Text)
    category = Column(String(50), nullable=False)
    priority = Column(String(20), default='medium')  # low, medium, high, urgent
    status = Column(String(20), default='pending')  # pending, in_progress, completed, cancelled
    due_date = Column(DateTime)
    completed_at = Column(DateTime)
    estimated_duration_minutes = Column(Integer)
    tags = Column(String(200))  # Comma-separated tags
    is_recurring = Column(Boolean, default=False)
    recurrence_pattern = Column(String(50))  # daily, weekly, monthly
    created_at = Column(DateTime, server_default=func.now())
    updated_at = Column(DateTime, onupdate=func.now())

    # Relationships
    user_id = Column(Integer, ForeignKey('users.id'))
    user = relationship("User", back_populates="tasks")

    def __repr__(self):
        return f"<Task(title='{self.title}', status='{self.status}', priority='{self.priority}')>"

    def is_overdue(self):
        """Check if task is overdue."""
        if self.due_date and self.status != 'completed':
            return datetime.now() > self.due_date
        return False

    def is_high_priority(self):
        """Check if task is high priority."""
        return self.priority in ['high', 'urgent']

class User(Base):
    """User model for task ownership."""
    __tablename__ = 'users'

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True)
    username = Column(String(50), unique=True)
    productivity_score = Column(Integer, default=0)
    total_tasks_completed = Column(Integer, default=0)
    created_at = Column(DateTime, server_default=func.now())

    # Relationships
    tasks = relationship("Task", back_populates="user")

    def __repr__(self):
        return f"<User(name='{self.name}', email='{self.email}')>"

class TaskCategory(Base):
    """Task categories for organization."""
    __tablename__ = 'task_categories'

    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False, unique=True)
    description = Column(Text)
    color = Column(String(20))  # Hex color code for UI
    icon = Column(String(50))   # Icon name/emoji
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, server_default=func.now())

    def __repr__(self):
        return f"<TaskCategory(name='{self.name}')>"

class VoiceCommand(Base):
    """Log of voice commands for analytics and debugging."""
    __tablename__ = 'voice_commands'

    id = Column(Integer, primary_key=True)
    raw_text = Column(Text, nullable=False)
    processed_intent = Column(String(50))
    confidence_score = Column(Float)
    execution_status = Column(String(20))
    response_text = Column(Text)
    processing_time_ms = Column(Integer)
    created_at = Column(DateTime, server_default=func.now())

    def __repr__(self):
        return f"<VoiceCommand(text='{self.raw_text[:50]}...', intent='{self.processed_intent}')>"

# Database initialization
def init_database(db_path="voicetask.db"):
    """Initialize database with tables."""
    engine = create_engine(f'sqlite:///{db_path}', echo=False)
    Base.metadata.create_all(engine)
    return engine

def get_session(engine):
    """Get database session."""
    Session = sessionmaker(bind=engine)
    return Session()