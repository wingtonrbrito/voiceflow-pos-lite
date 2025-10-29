"""Initialize database with sample data."""

import os
import sys
from datetime import datetime, timedelta
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from database.models import init_database, get_session
from database.operations import DatabaseOperations

def seed_database():
    """Seed database with initial sample data."""
    # Initialize database
    engine = init_database()
    session = get_session(engine)
    db_ops = DatabaseOperations(session)

    print("Seeding database with sample data...")

    # Create task categories
    categories_data = [
        {"name": "Work", "description": "Work-related tasks", "color": "#3B82F6", "icon": "💼"},
        {"name": "Personal", "description": "Personal tasks and errands", "color": "#10B981", "icon": "🏠"},
        {"name": "Health", "description": "Health and fitness tasks", "color": "#EF4444", "icon": "❤️"},
        {"name": "Learning", "description": "Educational and skill development", "color": "#8B5CF6", "icon": "📚"},
        {"name": "Shopping", "description": "Shopping and purchases", "color": "#F59E0B", "icon": "🛒"},
        {"name": "Social", "description": "Social and family activities", "color": "#EC4899", "icon": "👥"},
        {"name": "Finance", "description": "Financial and budget tasks", "color": "#14B8A6", "icon": "💰"},
    ]

    for cat_info in categories_data:
        try:
            category = db_ops.create_category(**cat_info)
            print(f"  Added category: {category.name}")
        except Exception as e:
            print(f"  Error adding category {cat_info['name']}: {e}")

    # Create sample users
    users_data = [
        {"name": "Demo User", "email": "demo@voicetask.com", "username": "demo"},
        {"name": "John Smith", "email": "john@email.com", "username": "john"},
        {"name": "Sarah Johnson", "email": "sarah@email.com", "username": "sarah"},
    ]

    created_users = []
    for user_info in users_data:
        try:
            user = db_ops.create_user(**user_info)
            created_users.append(user)
            print(f"  Added user: {user.name}")
        except Exception as e:
            print(f"  Error adding user {user_info['name']}: {e}")

    # Use first user as default for tasks
    default_user = created_users[0] if created_users else None

    # Create sample tasks
    today = datetime.now()
    tomorrow = today + timedelta(days=1)
    next_week = today + timedelta(days=7)
    yesterday = today - timedelta(days=1)

    tasks_data = [
        # Completed tasks
        {
            "title": "Complete project proposal",
            "description": "Finish and submit the Q1 project proposal to management",
            "category": "Work",
            "priority": "high",
            "status": "completed",
            "due_date": yesterday,
            "completed_at": yesterday,
            "estimated_duration_minutes": 120,
            "user_id": default_user.id if default_user else None
        },
        {
            "title": "Morning workout",
            "description": "30-minute cardio session at the gym",
            "category": "Health",
            "priority": "medium",
            "status": "completed",
            "due_date": today,
            "completed_at": today,
            "estimated_duration_minutes": 30,
            "user_id": default_user.id if default_user else None
        },
        {
            "title": "Read chapter 5 of Python book",
            "description": "Study advanced decorators and context managers",
            "category": "Learning",
            "priority": "medium",
            "status": "completed",
            "due_date": yesterday,
            "completed_at": yesterday,
            "estimated_duration_minutes": 60,
            "user_id": default_user.id if default_user else None
        },

        # Pending tasks - Today
        {
            "title": "Team standup meeting",
            "description": "Daily standup with development team at 10 AM",
            "category": "Work",
            "priority": "high",
            "status": "pending",
            "due_date": today,
            "estimated_duration_minutes": 15,
            "user_id": default_user.id if default_user else None
        },
        {
            "title": "Review pull requests",
            "description": "Review 3 pending pull requests from team members",
            "category": "Work",
            "priority": "high",
            "status": "in_progress",
            "due_date": today,
            "estimated_duration_minutes": 45,
            "user_id": default_user.id if default_user else None
        },
        {
            "title": "Buy groceries",
            "description": "Weekly grocery shopping - check list in notes app",
            "category": "Shopping",
            "priority": "medium",
            "status": "pending",
            "due_date": today,
            "estimated_duration_minutes": 60,
            "tags": "errands,weekly",
            "user_id": default_user.id if default_user else None
        },
        {
            "title": "Call mom",
            "description": "Weekly catch-up call with mom",
            "category": "Social",
            "priority": "medium",
            "status": "pending",
            "due_date": today,
            "estimated_duration_minutes": 30,
            "user_id": default_user.id if default_user else None
        },

        # Pending tasks - Tomorrow
        {
            "title": "Prepare quarterly report",
            "description": "Compile Q4 performance metrics and prepare presentation",
            "category": "Work",
            "priority": "urgent",
            "status": "pending",
            "due_date": tomorrow,
            "estimated_duration_minutes": 180,
            "tags": "report,quarterly,important",
            "user_id": default_user.id if default_user else None
        },
        {
            "title": "Dentist appointment",
            "description": "Annual dental checkup at 2 PM",
            "category": "Health",
            "priority": "high",
            "status": "pending",
            "due_date": tomorrow,
            "estimated_duration_minutes": 60,
            "user_id": default_user.id if default_user else None
        },
        {
            "title": "Update portfolio website",
            "description": "Add recent projects to personal portfolio",
            "category": "Personal",
            "priority": "medium",
            "status": "pending",
            "due_date": tomorrow,
            "estimated_duration_minutes": 90,
            "user_id": default_user.id if default_user else None
        },

        # Pending tasks - Next week
        {
            "title": "Complete LangGraph tutorial",
            "description": "Finish the advanced LangGraph multi-agent tutorial series",
            "category": "Learning",
            "priority": "medium",
            "status": "pending",
            "due_date": next_week,
            "estimated_duration_minutes": 240,
            "tags": "learning,ai,agents",
            "user_id": default_user.id if default_user else None
        },
        {
            "title": "Plan team offsite",
            "description": "Organize location, agenda, and logistics for team offsite",
            "category": "Work",
            "priority": "medium",
            "status": "pending",
            "due_date": next_week,
            "estimated_duration_minutes": 120,
            "user_id": default_user.id if default_user else None
        },
        {
            "title": "Pay credit card bill",
            "description": "Pay monthly credit card statement",
            "category": "Finance",
            "priority": "high",
            "status": "pending",
            "due_date": next_week,
            "estimated_duration_minutes": 10,
            "tags": "bills,monthly",
            "user_id": default_user.id if default_user else None
        },
        {
            "title": "Meal prep for the week",
            "description": "Prepare healthy meals for Monday through Friday",
            "category": "Health",
            "priority": "low",
            "status": "pending",
            "due_date": next_week,
            "estimated_duration_minutes": 150,
            "tags": "health,weekly,food",
            "is_recurring": True,
            "recurrence_pattern": "weekly",
            "user_id": default_user.id if default_user else None
        },
        {
            "title": "Research vacation destinations",
            "description": "Look up potential summer vacation spots and pricing",
            "category": "Personal",
            "priority": "low",
            "status": "pending",
            "due_date": next_week + timedelta(days=7),
            "estimated_duration_minutes": 60,
            "user_id": default_user.id if default_user else None
        },
    ]

    for task_info in tasks_data:
        try:
            task = db_ops.create_task(**task_info)
            print(f"  Created task: {task.title} ({task.status}, {task.priority})")
        except Exception as e:
            print(f"  Error creating task: {e}")

    # Create sample voice commands
    voice_commands = [
        {
            "raw_text": "add task prepare presentation due tomorrow",
            "processed_intent": "create_task",
            "confidence_score": 0.95,
            "execution_status": "success",
            "response_text": "Task created: 'Prepare presentation' due tomorrow",
            "processing_time_ms": 850
        },
        {
            "raw_text": "show my pending tasks",
            "processed_intent": "query_tasks",
            "confidence_score": 0.92,
            "execution_status": "success",
            "response_text": "You have 8 pending tasks",
            "processing_time_ms": 650
        },
        {
            "raw_text": "mark task morning workout as complete",
            "processed_intent": "update_task",
            "confidence_score": 0.89,
            "execution_status": "success",
            "response_text": "Task 'Morning workout' marked as completed",
            "processing_time_ms": 720
        },
        {
            "raw_text": "what's my productivity this week",
            "processed_intent": "analytics_query",
            "confidence_score": 0.88,
            "execution_status": "success",
            "response_text": "This week: 3 tasks completed, 8 pending. 75% completion rate",
            "processing_time_ms": 1200
        },
        {
            "raw_text": "show high priority tasks",
            "processed_intent": "query_tasks",
            "confidence_score": 0.93,
            "execution_status": "success",
            "response_text": "Found 4 high priority tasks",
            "processing_time_ms": 580
        }
    ]

    for cmd_info in voice_commands:
        try:
            cmd = db_ops.log_voice_command(**cmd_info)
            print(f"  Logged voice command: {cmd.raw_text[:40]}...")
        except Exception as e:
            print(f"  Error logging voice command: {e}")

    # Update user productivity scores
    if default_user:
        db_ops.update_user_productivity(default_user.id)
        print(f"  Updated productivity score for {default_user.name}")

    session.commit()
    session.close()
    print("\nDatabase seeded successfully!")
    print(f"Created {len(tasks_data)} tasks, {len(categories_data)} categories, {len(users_data)} users")

if __name__ == "__main__":
    seed_database()
