"""Intent parser agent for understanding voice commands."""

import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from voice.commands import CommandParser, ParsedCommand
from typing import Dict, Any, Optional
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class IntentParserAgent:
    """Agent responsible for parsing intents from voice commands."""

    def __init__(self):
        """Initialize the intent parser agent."""
        self.parser = CommandParser()

    def parse(self, text: str) -> ParsedCommand:
        """
        Parse voice command text into structured intent.

        Args:
            text: Raw voice command text

        Returns:
            ParsedCommand with intent and entities
        """
        logger.info(f"Parsing text: {text}")

        # Use command parser
        result = self.parser.parse(text)

        logger.info(f"Parsed intent: {result.intent.value}, confidence: {result.confidence}")

        return result

    def get_capabilities(self) -> Dict[str, Any]:
        """Get agent capabilities."""
        return {
            "name": "Intent Parser",
            "description": "Parses voice commands into structured intents",
            "supported_intents": [
                "completion", "inventory_check", "inventory_add",
                "report", "product_add", "help", "confirm", "cancel"
            ],
            "confidence_threshold": 0.5
        }