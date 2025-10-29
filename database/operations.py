"""Database operations for CRUD functionality."""

from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_
import uuid

from .models import Task, User, TaskCategory, VoiceCommand

class DatabaseOperations:
    """Handle all database operations."""

    def __init__(self, session: Session):
        self.session = session

    # Task operations
    def create_task(self, title: str, category: str, description: str = None,
                   priority: str = 'medium', due_date: datetime = None,
                   user_id: int = None, **kwargs) -> Task:
        """Create a new task."""
        task = Task(
            title=title,
            description=description,
            category=category,
            priority=priority,
            due_date=due_date,
            user_id=user_id,
            **kwargs
        )
        self.session.add(task)
        self.session.commit()
        return task

    def get_task(self, task_id: int = None, title: str = None) -> Optional[Task]:
        """Get task by ID or title."""
        query = self.session.query(Task)
        if task_id:
            return query.filter_by(id=task_id).first()
        elif title:
            return query.filter(Task.title.ilike(f'%{title}%')).first()
        return None

    def get_all_tasks(self, category: str = None, status: str = None,
                     priority: str = None, user_id: int = None) -> List[Task]:
        """Get all tasks, optionally filtered."""
        query = self.session.query(Task)
        if category:
            query = query.filter_by(category=category)
        if status:
            query = query.filter_by(status=status)
        if priority:
            query = query.filter_by(priority=priority)
        if user_id:
            query = query.filter_by(user_id=user_id)
        return query.order_by(Task.created_at.desc()).all()

    def update_task(self, task_id: int, **kwargs) -> Task:
        """Update task fields."""
        task = self.get_task(task_id=task_id)
        if task:
            for key, value in kwargs.items():
                if hasattr(task, key):
                    setattr(task, key, value)
            task.updated_at = datetime.now()
            self.session.commit()
        return task

    def update_task_status(self, task_id: int, status: str) -> Task:
        """Update task status."""
        task = self.get_task(task_id=task_id)
        if task:
            task.status = status
            if status == 'completed':
                task.completed_at = datetime.now()
            self.session.commit()
        return task

    def delete_task(self, task_id: int) -> bool:
        """Delete a task."""
        task = self.get_task(task_id=task_id)
        if task:
            self.session.delete(task)
            self.session.commit()
            return True
        return False

    def get_pending_tasks(self, user_id: int = None) -> List[Task]:
        """Get all pending tasks."""
        query = self.session.query(Task).filter_by(status='pending')
        if user_id:
            query = query.filter_by(user_id=user_id)
        return query.order_by(Task.due_date.asc()).all()

    def get_overdue_tasks(self, user_id: int = None) -> List[Task]:
        """Get tasks that are overdue."""
        query = self.session.query(Task).filter(
            Task.due_date < datetime.now(),
            Task.status.in_(['pending', 'in_progress'])
        )
        if user_id:
            query = query.filter_by(user_id=user_id)
        return query.all()

    def get_high_priority_tasks(self, user_id: int = None) -> List[Task]:
        """Get high priority tasks."""
        query = self.session.query(Task).filter(
            Task.priority.in_(['high', 'urgent']),
            Task.status != 'completed'
        )
        if user_id:
            query = query.filter_by(user_id=user_id)
        return query.all()

    def get_today_tasks(self, user_id: int = None) -> List[Task]:
        """Get tasks due today."""
        today_start = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        today_end = today_start + timedelta(days=1)

        query = self.session.query(Task).filter(
            Task.due_date >= today_start,
            Task.due_date < today_end
        )
        if user_id:
            query = query.filter_by(user_id=user_id)
        return query.all()

    def mark_task_complete(self, task_id: int) -> Task:
        """Mark task as complete."""
        return self.update_task_status(task_id, 'completed')

    def get_tasks_by_date_range(self, start_date: datetime, end_date: datetime,
                               user_id: int = None) -> List[Task]:
        """Get tasks within a date range."""
        query = self.session.query(Task).filter(
            Task.due_date >= start_date,
            Task.due_date < end_date
        )
        if user_id:
            query = query.filter_by(user_id=user_id)
        return query.all()

    def get_tasks_by_category(self, category: str, user_id: int = None) -> List[Task]:
        """Get all tasks in a specific category."""
        query = self.session.query(Task).filter_by(category=category)
        if user_id:
            query = query.filter_by(user_id=user_id)
        return query.all()

    def get_tasks_by_priority(self, priority: str, user_id: int = None) -> List[Task]:
        """Get all tasks with a specific priority."""
        query = self.session.query(Task).filter_by(priority=priority)
        if user_id:
            query = query.filter_by(user_id=user_id)
        return query.all()

    # User operations
    def create_user(self, name: str, email: str = None, username: str = None) -> User:
        """Create a new user."""
        user = User(name=name, email=email, username=username)
        self.session.add(user)
        self.session.commit()
        return user

    def get_user(self, user_id: int = None, username: str = None, email: str = None) -> Optional[User]:
        """Get user by ID, username, or email."""
        query = self.session.query(User)
        if user_id:
            return query.filter_by(id=user_id).first()
        elif username:
            return query.filter_by(username=username).first()
        elif email:
            return query.filter_by(email=email).first()
        return None

    def get_all_users(self) -> List[User]:
        """Get all users."""
        return self.session.query(User).all()

    def update_user_productivity(self, user_id: int) -> User:
        """Update user productivity metrics after task completion."""
        user = self.get_user(user_id=user_id)
        if user:
            completed_tasks = self.session.query(Task).filter_by(
                user_id=user_id,
                status='completed'
            ).count()
            user.total_tasks_completed = completed_tasks
            user.productivity_score = completed_tasks * 10  # Simple scoring
            self.session.commit()
        return user

    # Task Category operations
    def create_category(self, name: str, description: str = None,
                       color: str = None, icon: str = None) -> TaskCategory:
        """Create a new task category."""
        category = TaskCategory(
            name=name,
            description=description,
            color=color,
            icon=icon
        )
        self.session.add(category)
        self.session.commit()
        return category

    def get_category(self, category_id: int = None, name: str = None) -> Optional[TaskCategory]:
        """Get category by ID or name."""
        query = self.session.query(TaskCategory)
        if category_id:
            return query.filter_by(id=category_id).first()
        elif name:
            return query.filter(TaskCategory.name.ilike(f'%{name}%')).first()
        return None

    def get_all_categories(self, active_only: bool = True) -> List[TaskCategory]:
        """Get all categories."""
        query = self.session.query(TaskCategory)
        if active_only:
            query = query.filter_by(is_active=True)
        return query.all()

    # Analytics and Reporting
    def get_task_statistics(self, user_id: int = None, days: int = 30) -> Dict[str, Any]:
        """Get task completion statistics."""
        start_date = datetime.now() - timedelta(days=days)

        query = self.session.query(Task).filter(Task.created_at >= start_date)
        if user_id:
            query = query.filter_by(user_id=user_id)

        all_tasks = query.all()
        completed_tasks = [t for t in all_tasks if t.status == 'completed']
        pending_tasks = [t for t in all_tasks if t.status == 'pending']
        in_progress_tasks = [t for t in all_tasks if t.status == 'in_progress']
        overdue_tasks = [t for t in all_tasks if t.is_overdue()]

        # Calculate average completion time
        completion_times = []
        for task in completed_tasks:
            if task.completed_at and task.created_at:
                delta = task.completed_at - task.created_at
                completion_times.append(delta.total_seconds() / 3600)  # Convert to hours

        avg_completion_time = sum(completion_times) / len(completion_times) if completion_times else 0

        return {
            'total_tasks': len(all_tasks),
            'completed': len(completed_tasks),
            'pending': len(pending_tasks),
            'in_progress': len(in_progress_tasks),
            'overdue_tasks': len(overdue_tasks),
            'completion_rate': (len(completed_tasks) / len(all_tasks) * 100) if all_tasks else 0,
            'high_priority_count': len([t for t in all_tasks if t.is_high_priority()]),
            'avg_completion_time_hours': avg_completion_time,
            'by_category': self.get_task_count_by_category(user_id=user_id),
            'by_priority': self.get_task_count_by_priority(user_id=user_id)
        }

    def get_daily_summary(self, date: datetime = None, user_id: int = None) -> Dict[str, Any]:
        """Get summary for a specific day."""
        if date is None:
            date = datetime.now()

        day_start = date.replace(hour=0, minute=0, second=0, microsecond=0)
        day_end = day_start + timedelta(days=1)

        query = self.session.query(Task).filter(
            Task.created_at >= day_start,
            Task.created_at < day_end
        )
        if user_id:
            query = query.filter_by(user_id=user_id)

        tasks = query.all()
        completed = [t for t in tasks if t.status == 'completed']

        return {
            'date': day_start.date(),
            'tasks_created': len(tasks),
            'tasks_completed': len(completed),
            'completion_rate': (len(completed) / len(tasks) * 100) if tasks else 0
        }

    def get_task_count_by_category(self, user_id: int = None) -> Dict[str, int]:
        """Get task count grouped by category."""
        query = self.session.query(
            Task.category,
            func.count(Task.id).label('count')
        )
        if user_id:
            query = query.filter_by(user_id=user_id)

        query = query.group_by(Task.category)
        results = query.all()

        return {category: count for category, count in results}

    def get_task_count_by_priority(self, user_id: int = None) -> Dict[str, int]:
        """Get task count grouped by priority."""
        query = self.session.query(
            Task.priority,
            func.count(Task.id).label('count')
        )
        if user_id:
            query = query.filter_by(user_id=user_id)

        query = query.group_by(Task.priority)
        results = query.all()

        return {priority: count for priority, count in results}

    def get_completion_trend(self, days: int = 7, user_id: int = None) -> List[Dict[str, Any]]:
        """Get daily completion trend for the last N days."""
        trend = []
        for i in range(days):
            date = datetime.now() - timedelta(days=i)
            summary = self.get_daily_summary(date, user_id)
            trend.append(summary)
        return list(reversed(trend))

    # Voice Command logging
    def log_voice_command(self, raw_text: str, processed_intent: str = None,
                         confidence_score: float = None, execution_status: str = None,
                         response_text: str = None, processing_time_ms: int = None) -> VoiceCommand:
        """Log a voice command for analytics."""
        command = VoiceCommand(
            raw_text=raw_text,
            processed_intent=processed_intent,
            confidence_score=confidence_score,
            execution_status=execution_status,
            response_text=response_text,
            processing_time_ms=processing_time_ms
        )
        self.session.add(command)
        self.session.commit()
        return command

    def get_voice_commands(self, limit: int = 100) -> List[VoiceCommand]:
        """Get recent voice commands."""
        return self.session.query(VoiceCommand).order_by(
            VoiceCommand.created_at.desc()
        ).limit(limit).all()

    def get_voice_command_stats(self, days: int = 7) -> Dict[str, Any]:
        """Get voice command usage statistics."""
        start_date = datetime.now() - timedelta(days=days)

        commands = self.session.query(VoiceCommand).filter(
            VoiceCommand.created_at >= start_date
        ).all()

        if not commands:
            return {
                'total_commands': 0,
                'success_rate': 0,
                'avg_confidence': 0,
                'most_common_intent': None
            }

        successful = [c for c in commands if c.execution_status == 'success']
        intents = {}
        for cmd in commands:
            if cmd.processed_intent:
                intents[cmd.processed_intent] = intents.get(cmd.processed_intent, 0) + 1

        return {
            'total_commands': len(commands),
            'success_rate': (len(successful) / len(commands) * 100) if commands else 0,
            'avg_confidence': sum(c.confidence_score or 0 for c in commands) / len(commands),
            'most_common_intent': max(intents.items(), key=lambda x: x[1])[0] if intents else None
        }
