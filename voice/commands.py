"""Voice command patterns and parsing."""

import re
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
from enum import Enum
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class CommandIntent(Enum):
    """Possible command intents."""
    CREATE_TASK = "create_task"
    UPDATE_TASK = "update_task"
    DELETE_TASK = "delete_task"
    QUERY_TASKS = "query_tasks"
    MARK_COMPLETE = "mark_complete"
    SET_PRIORITY = "set_priority"
    REPORT = "report"
    HELP = "help"
    CANCEL = "cancel"
    CONFIRM = "confirm"
    UNKNOWN = "unknown"

@dataclass
class ParsedCommand:
    """Structured representation of a parsed voice command."""
    intent: CommandIntent
    entities: Dict[str, Any]
    confidence: float
    raw_text: str
    matched_pattern: Optional[str] = None

class CommandPatterns:
    """Define regex patterns for different command types."""

    # Task creation patterns
    CREATE_TASK_PATTERNS = [
        # "add task prepare presentation due tomorrow"
        r"add\s+task\s+(.+?)\s+due\s+(.+)",
        # "create task buy groceries"
        r"create\s+task\s+(.+)",
        # "new task finish report by Friday"
        r"new\s+task\s+(.+?)\s+by\s+(.+)",
        # "remind me to call mom tomorrow"
        r"remind\s+me\s+to\s+(.+?)\s+(?:by|on|at)?\s*(.+)?",
        # "I need to prepare slides"
        r"(?:I\s+)?need\s+to\s+(.+)",
    ]

    # Task update patterns
    UPDATE_TASK_PATTERNS = [
        # "update task prepare presentation"
        r"update\s+task\s+(.+)",
        # "change deadline for presentation to Friday"
        r"change\s+deadline\s+for\s+(.+?)\s+to\s+(.+)",
        # "reschedule task to tomorrow"
        r"reschedule\s+(.+?)\s+to\s+(.+)",
    ]

    # Task completion patterns
    MARK_COMPLETE_PATTERNS = [
        # "mark task as complete"
        r"mark\s+(?:task\s+)?(.+?)\s+(?:as\s+)?complete(?:d)?",
        # "finish task workout"
        r"finish(?:ed)?\s+(?:task\s+)?(.+)",
        # "done with presentation"
        r"done\s+with\s+(.+)",
        # "complete task buy groceries"
        r"complete\s+(?:task\s+)?(.+)",
    ]

    # Task query patterns
    QUERY_TASKS_PATTERNS = [
        # "show my pending tasks"
        r"show\s+(?:my\s+)?pending\s+tasks",
        # "what tasks do I have"
        r"what\s+tasks\s+do\s+I\s+have",
        # "what tasks are overdue"
        r"what\s+tasks\s+(?:are|is)\s+overdue",
        # "list all tasks"
        r"list\s+(?:all\s+)?tasks",
        # "show tasks for today"
        r"show\s+tasks\s+(?:for\s+)?(.+)",
        # "what's overdue"
        r"what(?:'s|\s+is)\s+overdue",
        # "show high priority tasks"
        r"show\s+(high|urgent|low|medium)\s+priority\s+tasks",
    ]

    # Priority setting patterns
    SET_PRIORITY_PATTERNS = [
        # "set priority of task to high"
        r"set\s+priority\s+of\s+(.+?)\s+to\s+(high|urgent|medium|low)",
        # "make task urgent"
        r"make\s+(.+?)\s+(high|urgent|medium|low)\s+priority",
        # "this is urgent"
        r"(?:mark\s+)?(.+?)\s+(?:as\s+)?(?:is\s+)?(urgent|high|low|medium)",
    ]

    # Task deletion patterns
    DELETE_TASK_PATTERNS = [
        # "delete task buy groceries"
        r"delete\s+(?:task\s+)?(.+)",
        # "remove task from list"
        r"remove\s+(?:task\s+)?(.+)",
        # "cancel task meeting"
        r"cancel\s+(?:task\s+)?(.+)",
    ]

    # Report patterns
    REPORT_PATTERNS = [
        # "show today's completed tasks"
        r"show\s+today(?:'s)?\s+(?:completed\s+)?tasks",
        # "what's my productivity this week"
        r"what(?:'s|\s+is)\s+my\s+productivity\s+(?:this\s+)?(.+)",
        # "task summary"
        r"task\s+summary",
        # "how many tasks completed"
        r"how\s+many\s+tasks\s+(?:have\s+I\s+)?completed",
        # "show me my stats"
        r"show\s+(?:me\s+)?(?:my\s+)?stats",
        # "completion rate"
        r"completion\s+rate",
    ]

    # Help patterns
    HELP_PATTERNS = [
        r"help",
        r"what\s+can\s+(?:you|I)\s+(?:do|say)",
        r"show\s+commands",
        r"how\s+do\s+I\s+(.+)",
    ]

    # Confirmation patterns
    CONFIRM_PATTERNS = [
        r"yes+",
        r"confirm",
        r"correct",
        r"that(?:'s)?\s+right",
        r"go\s+ahead",
    ]

    CANCEL_PATTERNS = [
        r"no+",
        r"cancel",
        r"stop",
        r"never\s*mind",
        r"forget\s+it",
    ]

class CommandParser:
    """Parse voice commands into structured intents and entities."""

    def __init__(self):
        self.patterns = CommandPatterns()

        # Task category variations
        self.category_aliases = {
            "work": ["work", "job", "office", "business"],
            "personal": ["personal", "home", "house"],
            "health": ["health", "fitness", "exercise", "workout"],
            "learning": ["learning", "study", "education", "course"],
            "shopping": ["shopping", "errands", "buy", "purchase"],
            "social": ["social", "family", "friends"],
            "finance": ["finance", "money", "bills", "budget"],
        }

        # Priority level aliases
        self.priority_aliases = {
            "urgent": ["urgent", "critical", "asap"],
            "high": ["high", "important"],
            "medium": ["medium", "normal", "regular"],
            "low": ["low", "minor", "someday"],
        }

        # Number words to digits
        self.number_words = {
            "one": 1, "two": 2, "three": 3, "four": 4, "five": 5,
            "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
            "a": 1, "an": 1,
        }

    def parse(self, text: str) -> ParsedCommand:
        """
        Parse voice command text into structured command.

        Args:
            text: Raw voice command text

        Returns:
            ParsedCommand with intent and entities
        """
        # Normalize text
        text = text.lower().strip()

        # Replace number words with digits
        text = self._normalize_numbers(text)

        # Try to match against different pattern groups
        # Check task creation patterns
        result = self._match_patterns(text, self.patterns.CREATE_TASK_PATTERNS, CommandIntent.CREATE_TASK)
        if result:
            return self._create_task_command(text, result)

        # Check task completion patterns
        result = self._match_patterns(text, self.patterns.MARK_COMPLETE_PATTERNS, CommandIntent.MARK_COMPLETE)
        if result:
            return self._mark_complete_command(text, result)

        # Check task query patterns
        result = self._match_patterns(text, self.patterns.QUERY_TASKS_PATTERNS, CommandIntent.QUERY_TASKS)
        if result:
            return self._query_tasks_command(text, result)

        # Check priority setting patterns
        result = self._match_patterns(text, self.patterns.SET_PRIORITY_PATTERNS, CommandIntent.SET_PRIORITY)
        if result:
            return self._set_priority_command(text, result)

        # Check task update patterns
        result = self._match_patterns(text, self.patterns.UPDATE_TASK_PATTERNS, CommandIntent.UPDATE_TASK)
        if result:
            return self._update_task_command(text, result)

        # Check task deletion patterns
        result = self._match_patterns(text, self.patterns.DELETE_TASK_PATTERNS, CommandIntent.DELETE_TASK)
        if result:
            return self._delete_task_command(text, result)

        # Check report patterns
        result = self._match_patterns(text, self.patterns.REPORT_PATTERNS, CommandIntent.REPORT)
        if result:
            return self._create_report_command(text, result)

        # Check help patterns
        if self._match_patterns(text, self.patterns.HELP_PATTERNS, CommandIntent.HELP):
            return ParsedCommand(
                intent=CommandIntent.HELP,
                entities={},
                confidence=0.95,
                raw_text=text
            )

        # Check confirmation patterns
        if self._match_patterns(text, self.patterns.CONFIRM_PATTERNS, CommandIntent.CONFIRM):
            return ParsedCommand(
                intent=CommandIntent.CONFIRM,
                entities={"confirmed": True},
                confidence=0.95,
                raw_text=text
            )

        # Check cancellation patterns
        if self._match_patterns(text, self.patterns.CANCEL_PATTERNS, CommandIntent.CANCEL):
            return ParsedCommand(
                intent=CommandIntent.CANCEL,
                entities={"cancelled": True},
                confidence=0.95,
                raw_text=text
            )

        # Unknown command
        return ParsedCommand(
            intent=CommandIntent.UNKNOWN,
            entities={"text": text},
            confidence=0.0,
            raw_text=text
        )

    def _normalize_numbers(self, text: str) -> str:
        """Convert number words to digits."""
        words = text.split()
        normalized = []

        for word in words:
            if word in self.number_words:
                normalized.append(str(self.number_words[word]))
            else:
                normalized.append(word)

        return " ".join(normalized)

    def _match_patterns(self, text: str, patterns: List[str], intent: CommandIntent) -> Optional[Tuple[re.Match, str]]:
        """Try to match text against list of patterns."""
        for pattern in patterns:
            match = re.search(pattern, text, re.IGNORECASE)
            if match:
                return (match, pattern)
        return None

    def _parse_due_date(self, date_text: str) -> str:
        """Parse relative date text like 'tomorrow', 'friday', 'next week'."""
        date_text = date_text.lower().strip()
        # Return as-is for now, will be parsed by agent
        return date_text

    def _normalize_category(self, text: str) -> str:
        """Normalize category name using aliases."""
        text = text.lower().strip()
        for canonical, aliases in self.category_aliases.items():
            if text in aliases:
                return canonical
        return "Personal"  # Default category

    def _normalize_priority(self, text: str) -> str:
        """Normalize priority level using aliases."""
        text = text.lower().strip()
        for canonical, aliases in self.priority_aliases.items():
            if text in aliases:
                return canonical
        return "medium"  # Default priority

    def _create_task_command(self, text: str, match_result: Tuple[re.Match, str]) -> ParsedCommand:
        """Create task creation command."""
        match, pattern = match_result
        groups = match.groups()

        entities = {}

        # Parse based on pattern structure
        if "add\s+task" in pattern or "create\s+task" in pattern:
            if len(groups) == 2:
                # "add task X due Y"
                entities = {
                    "title": groups[0].strip(),
                    "due_date": self._parse_due_date(groups[1])
                }
            else:
                # "create task X"
                entities = {"title": groups[0].strip()}
        elif "new\s+task" in pattern and len(groups) == 2:
            # "new task X by Y"
            entities = {
                "title": groups[0].strip(),
                "due_date": self._parse_due_date(groups[1])
            }
        elif "remind\s+me" in pattern:
            # "remind me to X (by Y)"
            entities = {"title": groups[0].strip()}
            if len(groups) > 1 and groups[1]:
                entities["due_date"] = self._parse_due_date(groups[1])
        elif "need\s+to" in pattern:
            # "I need to X"
            entities = {"title": groups[0].strip()}

        # Set default category
        entities["category"] = self._normalize_category(text)

        return ParsedCommand(
            intent=CommandIntent.CREATE_TASK,
            entities=entities,
            confidence=0.9,
            raw_text=text,
            matched_pattern=pattern
        )

    def _mark_complete_command(self, text: str, match_result: Tuple[re.Match, str]) -> ParsedCommand:
        """Create task completion command."""
        match, pattern = match_result
        groups = match.groups()

        entities = {
            "task_title": groups[0].strip() if groups else "",
            "status": "completed"
        }

        return ParsedCommand(
            intent=CommandIntent.MARK_COMPLETE,
            entities=entities,
            confidence=0.9,
            raw_text=text,
            matched_pattern=pattern
        )

    def _query_tasks_command(self, text: str, match_result: Tuple[re.Match, str]) -> ParsedCommand:
        """Create task query command."""
        match, pattern = match_result
        groups = match.groups()

        entities = {}

        if "pending" in text:
            entities["status"] = "pending"
        elif "overdue" in text:
            entities["filter"] = "overdue"
        elif "today" in text:
            entities["filter"] = "today"
        elif groups and any(p in groups[0] for p in ["high", "urgent", "low", "medium"]):
            entities["priority"] = groups[0]

        return ParsedCommand(
            intent=CommandIntent.QUERY_TASKS,
            entities=entities,
            confidence=0.85,
            raw_text=text,
            matched_pattern=pattern
        )

    def _set_priority_command(self, text: str, match_result: Tuple[re.Match, str]) -> ParsedCommand:
        """Create priority setting command."""
        match, pattern = match_result
        groups = match.groups()

        entities = {
            "task_title": groups[0].strip(),
            "priority": self._normalize_priority(groups[1] if len(groups) > 1 else groups[0])
        }

        return ParsedCommand(
            intent=CommandIntent.SET_PRIORITY,
            entities=entities,
            confidence=0.85,
            raw_text=text,
            matched_pattern=pattern
        )

    def _update_task_command(self, text: str, match_result: Tuple[re.Match, str]) -> ParsedCommand:
        """Create task update command."""
        match, pattern = match_result
        groups = match.groups()

        entities = {"task_title": groups[0].strip()}
        if len(groups) > 1:
            entities["due_date"] = self._parse_due_date(groups[1])

        return ParsedCommand(
            intent=CommandIntent.UPDATE_TASK,
            entities=entities,
            confidence=0.8,
            raw_text=text,
            matched_pattern=pattern
        )

    def _delete_task_command(self, text: str, match_result: Tuple[re.Match, str]) -> ParsedCommand:
        """Create task deletion command."""
        match, pattern = match_result
        groups = match.groups()

        entities = {"task_title": groups[0].strip()}

        return ParsedCommand(
            intent=CommandIntent.DELETE_TASK,
            entities=entities,
            confidence=0.85,
            raw_text=text,
            matched_pattern=pattern
        )

    def _create_report_command(self, text: str, match_result: Tuple[re.Match, str]) -> ParsedCommand:
        """Create report command."""
        match, pattern = match_result
        groups = match.groups()

        # Determine report type based on pattern
        if "productivity" in text:
            report_type = "productivity"
        elif "completion" in text or "rate" in text:
            report_type = "completion_rate"
        elif "stats" in text or "summary" in text:
            report_type = "task_summary"
        else:
            report_type = "daily_tasks"

        # Determine time period
        period = "today"  # Default
        if groups and groups[0]:
            period = groups[0].strip()
        elif "week" in text:
            period = "week"
        elif "month" in text:
            period = "month"

        entities = {
            "report_type": report_type,
            "period": period
        }

        return ParsedCommand(
            intent=CommandIntent.REPORT,
            entities=entities,
            confidence=0.8,
            raw_text=text,
            matched_pattern=pattern
        )

# Example usage and testing
def test_parser():
    """Test command parser with various inputs."""
    parser = CommandParser()

    test_commands = [
        "add task prepare presentation due tomorrow",
        "create task buy groceries",
        "mark task workout as complete",
        "show my pending tasks",
        "what tasks are overdue",
        "set priority of presentation to high",
        "what's my productivity this week",
        "show task summary",
        "delete task old meeting",
        "help",
        "yes",
        "cancel"
    ]

    for command in test_commands:
        result = parser.parse(command)
        print(f"\nCommand: '{command}'")
        print(f"Intent: {result.intent.value}")
        print(f"Entities: {result.entities}")
        print(f"Confidence: {result.confidence:.2f}")

if __name__ == "__main__":
    test_parser()