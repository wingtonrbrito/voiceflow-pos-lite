"""Voice synthesis module for text-to-speech."""

import os
import io
import time
import queue
import threading
import pyttsx3
from typing import Optional, List, Dict, Any
import logging
from dataclasses import dataclass
from enum import Enum

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class VoiceGender(Enum):
    """Voice gender options."""
    MALE = "male"
    FEMALE = "female"
    NEUTRAL = "neutral"

@dataclass
class VoiceMessage:
    """Structure for voice messages."""
    text: str
    priority: int = 5  # 1 = highest, 10 = lowest
    voice_id: Optional[str] = None
    rate: Optional[int] = None
    volume: Optional[float] = None

class VoiceSynthesisService:
    """Handle text-to-speech with queuing and multiple voice options."""

    def __init__(self, backend: str = "pyttsx3", voice_gender: VoiceGender = VoiceGender.FEMALE):
        """
        Initialize voice synthesis service.

        Args:
            backend: TTS backend ('pyttsx3', 'openai', 'elevenlabs')
            voice_gender: Preferred voice gender
        """
        self.backend = backend
        self.voice_gender = voice_gender

        # Initialize pyttsx3 engine
        self.engine = pyttsx3.init()
        self._configure_voice()

        # Message queue for async speaking
        self.message_queue = queue.PriorityQueue()
        self.is_speaking = False
        self.worker_thread = None

    def _configure_voice(self):
        """Configure voice settings."""
        # Set voice properties
        self.engine.setProperty('rate', 175)  # Speed of speech
        self.engine.setProperty('volume', 0.9)  # Volume level (0.0 to 1.0)

        # Select voice based on gender preference
        voices = self.engine.getProperty('voices')
        if voices:
            # Try to find voice matching gender preference
            for voice in voices:
                if self.voice_gender == VoiceGender.FEMALE and 'female' in voice.name.lower():
                    self.engine.setProperty('voice', voice.id)
                    break
                elif self.voice_gender == VoiceGender.MALE and 'male' in voice.name.lower() and 'female' not in voice.name.lower():
                    self.engine.setProperty('voice', voice.id)
                    break
            else:
                # Use first available voice if no match found
                self.engine.setProperty('voice', voices[0].id)

    def speak_immediate(self, text: str, wait: bool = True):
        """
        Speak text immediately (blocking or non-blocking).

        Args:
            text: Text to speak
            wait: If True, wait for speech to complete
        """
        try:
            self.engine.say(text)

            if wait:
                self.engine.runAndWait()
            else:
                # Start speech in background
                threading.Thread(target=self.engine.runAndWait, daemon=True).start()

            logger.info(f"Speaking: {text[:50]}...")

        except Exception as e:
            logger.error(f"Error in speak_immediate: {e}")

    def queue_message(self, text: str, priority: int = 5):
        """
        Add message to speech queue.

        Args:
            text: Text to speak
            priority: Message priority (1 = highest, 10 = lowest)
        """
        message = VoiceMessage(text=text, priority=priority)
        self.message_queue.put((priority, time.time(), message))

        # Start worker if not running
        if not self.is_speaking:
            self.start_queue_worker()

        logger.info(f"Queued message with priority {priority}: {text[:30]}...")

    def start_queue_worker(self):
        """Start background worker for processing speech queue."""
        if not self.is_speaking:
            self.is_speaking = True
            self.worker_thread = threading.Thread(target=self._process_queue, daemon=True)
            self.worker_thread.start()

    def _process_queue(self):
        """Process messages from the queue."""
        while self.is_speaking:
            try:
                # Get message from queue with timeout
                priority, timestamp, message = self.message_queue.get(timeout=1)

                # Speak the message
                self.engine.say(message.text)
                self.engine.runAndWait()

                logger.info(f"Spoke queued message: {message.text[:50]}...")

            except queue.Empty:
                # No messages in queue, stop worker
                self.is_speaking = False
                break
            except Exception as e:
                logger.error(f"Error processing queue: {e}")

    def stop_speaking(self):
        """Stop current speech and clear queue."""
        try:
            self.engine.stop()
            # Clear the queue
            while not self.message_queue.empty():
                self.message_queue.get()
            self.is_speaking = False
            logger.info("Stopped speaking and cleared queue")
        except Exception as e:
            logger.error(f"Error stopping speech: {e}")

    def get_available_voices(self) -> List[Dict[str, str]]:
        """Get list of available voices."""
        voices = []
        for voice in self.engine.getProperty('voices'):
            voices.append({
                'id': voice.id,
                'name': voice.name,
                'languages': voice.languages,
                'gender': voice.gender if hasattr(voice, 'gender') else 'unknown'
            })
        return voices

    def set_voice_by_id(self, voice_id: str):
        """Set voice by ID."""
        self.engine.setProperty('voice', voice_id)

    def set_speech_rate(self, rate: int):
        """
        Set speech rate.

        Args:
            rate: Words per minute (typical range: 100-200)
        """
        self.engine.setProperty('rate', rate)

    def set_volume(self, volume: float):
        """
        Set speech volume.

        Args:
            volume: Volume level (0.0 to 1.0)
        """
        self.engine.setProperty('volume', max(0.0, min(1.0, volume)))

class ResponseTemplates:
    """Pre-defined response templates for common scenarios."""

    # Success messages
    SALE_SUCCESS = "Sale completed successfully. Transaction ID: {transaction_id}"
    PRODUCT_ADDED = "Added {quantity} {product} to the sale"
    INVENTORY_UPDATED = "Inventory updated. {product} now has {quantity} units"

    # Informational messages
    INVENTORY_STATUS = "{product} inventory: {quantity} units available"
    SALES_TOTAL = "Today's sales total: ${amount}"
    LOW_STOCK_ALERT = "Warning: {product} is low on stock with only {quantity} units"
    TOP_SELLING = "Top selling item is {product} with {quantity} units sold"

    # Error messages
    PRODUCT_NOT_FOUND = "Sorry, I couldn't find {product} in the inventory"
    INSUFFICIENT_STOCK = "Insufficient stock for {product}. Only {available} units available"
    COMMAND_NOT_UNDERSTOOD = "I didn't understand that command. Please try again"
    PROCESSING_ERROR = "There was an error processing your request"

    # Confirmation messages
    CONFIRM_SALE = "Confirm sale: {items} for {customer}?"
    CONFIRM_ACTION = "Are you sure you want to {action}?"

    # Greeting and help
    GREETING = "VoiceFlow POS is ready. How can I help you today?"
    HELP_MESSAGE = "You can say commands like: sell items, check inventory, or show sales report"
    WAKE_WORD_DETECTED = "Yes, I'm listening"

class VoiceFeedback:
    """Handle voice feedback for different scenarios."""

    def __init__(self, synthesis_service: VoiceSynthesisService):
        self.synthesis = synthesis_service
        self.templates = ResponseTemplates()

    def sale_success(self, transaction_id: str, items: List[str], total: float):
        """Provide feedback for successful sale."""
        items_text = ", ".join(items)
        message = f"Sale completed. {items_text}. Total: ${total:.2f}. Transaction: {transaction_id[-6:]}"
        self.synthesis.queue_message(message, priority=2)

    def inventory_alert(self, product: str, quantity: int):
        """Alert for low inventory."""
        if quantity == 0:
            message = f"Alert: {product} is out of stock"
            priority = 1
        elif quantity <= 5:
            message = f"Warning: {product} has only {quantity} units left"
            priority = 2
        else:
            message = self.templates.INVENTORY_STATUS.format(
                product=product, quantity=quantity
            )
            priority = 5

        self.synthesis.queue_message(message, priority=priority)

    def error_feedback(self, error_type: str, details: str = ""):
        """Provide error feedback."""
        if error_type == "product_not_found":
            message = f"Sorry, I couldn't find that product. {details}"
        elif error_type == "insufficient_stock":
            message = f"Not enough stock available. {details}"
        elif error_type == "command_error":
            message = f"I didn't understand that command. {details}"
        else:
            message = f"There was an error: {details}"

        self.synthesis.queue_message(message, priority=3)

    def confirmation_request(self, action: str, details: str):
        """Request confirmation for an action."""
        message = f"Please confirm: {action}. {details}. Say yes to confirm or no to cancel."
        self.synthesis.queue_message(message, priority=2)

    def provide_help(self):
        """Provide help information."""
        help_text = """
        You can use these voice commands:
        - Sell items: Say 'sell 2 lattes to John'
        - Check inventory: Say 'check inventory for coffee'
        - View sales: Say 'show today's sales'
        - Add products: Say 'add new product'
        - Get reports: Say 'what's our best selling item'
        """
        self.synthesis.queue_message(help_text, priority=4)

# Convenience functions
def create_voice_synthesis(gender: VoiceGender = VoiceGender.FEMALE) -> VoiceSynthesisService:
    """Create and configure voice synthesis service."""
    return VoiceSynthesisService(voice_gender=gender)

def test_voice_synthesis():
    """Test voice synthesis with sample messages."""
    service = create_voice_synthesis()

    # Test immediate speech
    print("Testing immediate speech...")
    service.speak_immediate("Hello! VoiceFlow POS system is starting up.", wait=True)

    # Test queued messages
    print("Testing queued messages...")
    service.queue_message("This is a low priority message", priority=8)
    service.queue_message("This is a high priority alert!", priority=1)
    service.queue_message("This is a normal message", priority=5)

    # Wait for queue to process
    time.sleep(10)

    print("Voice synthesis test complete")

if __name__ == "__main__":
    test_voice_synthesis()