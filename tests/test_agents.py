"""Tests for VoiceFlow POS agents."""

import pytest
import sys
import os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.intent_parser import IntentParserAgent
from agents.inventory_agent import InventoryAgent
from agents.sales_agent import SalesAgent
from agents.report_agent import ReportAgent
from agents.orchestrator import VoiceFlowOrchestrator
from voice.commands import CommandParser, CommandIntent
from database.models import init_database, get_session
from database.operations import DatabaseOperations

class TestIntentParser:
    """Test intent parser agent."""

    def setup_method(self):
        """Set up test fixtures."""
        self.parser = IntentParserAgent()

    def test_parse_sale_command(self):
        """Test parsing sale commands."""
        result = self.parser.parse("sell 2 lattes to John")
        assert result.intent == CommandIntent.SALE
        assert result.entities["quantity"] == 2
        assert result.entities["product"] == "latte"
        assert result.entities["customer"] == "John"

    def test_parse_inventory_command(self):
        """Test parsing inventory commands."""
        result = self.parser.parse("check inventory for coffee")
        assert result.intent == CommandIntent.INVENTORY_CHECK
        assert result.entities["product"] == "coffee"

    def test_parse_report_command(self):
        """Test parsing report commands."""
        result = self.parser.parse("show today's sales")
        assert result.intent == CommandIntent.REPORT
        assert result.entities["report_type"] == "daily_sales"

    def test_parse_unknown_command(self):
        """Test parsing unknown commands."""
        result = self.parser.parse("random gibberish command")
        assert result.intent == CommandIntent.UNKNOWN
        assert result.confidence == 0.0

class TestCommandParser:
    """Test command parser functionality."""

    def setup_method(self):
        """Set up test fixtures."""
        self.parser = CommandParser()

    def test_number_normalization(self):
        """Test number word conversion."""
        result = self.parser.parse("sell three coffees to John")
        assert result.entities["quantity"] == 3

    def test_product_aliases(self):
        """Test product name normalization."""
        result = self.parser.parse("sell 2 cafe lattes")
        assert result.entities["product"] == "latte"

    def test_various_sale_patterns(self):
        """Test different sale command patterns."""
        patterns = [
            ("2 lattes for table 5", {"quantity": 2, "product": "latte", "customer": "table 5"}),
            ("ring up 3 mochas", {"quantity": 3, "product": "mocha"}),
            ("charge John for 2 cappuccinos", {"customer": "John", "quantity": 2, "product": "cappuccino"})
        ]

        for command, expected in patterns:
            result = self.parser.parse(command)
            assert result.intent == CommandIntent.SALE
            for key, value in expected.items():
                assert result.entities[key] == value

class TestDatabaseOperations:
    """Test database operations."""

    def setup_method(self):
        """Set up test database."""
        self.engine = init_database(":memory:")  # In-memory database for testing
        self.session = get_session(self.engine)
        self.db_ops = DatabaseOperations(self.session)

    def teardown_method(self):
        """Clean up after tests."""
        self.session.close()

    def test_create_product(self):
        """Test product creation."""
        product = self.db_ops.create_product(
            name="Test Coffee",
            price=4.99,
            category="Coffee",
            quantity=100
        )
        assert product.name == "Test Coffee"
        assert product.price == 4.99
        assert product.quantity == 100

    def test_create_sale(self):
        """Test sale creation."""
        # Create a product first
        product = self.db_ops.create_product(
            name="Test Latte",
            price=5.00,
            category="Coffee",
            quantity=50
        )

        # Create a sale
        sale = self.db_ops.create_sale(
            items=[{"name": "Test Latte", "quantity": 2}],
            customer_name="Test Customer"
        )

        assert sale.transaction_id is not None
        assert len(sale.items) == 1
        assert sale.items[0].quantity == 2

        # Check inventory was updated
        updated_product = self.db_ops.get_product(product_id=product.id)
        assert updated_product.quantity == 48

    def test_insufficient_stock(self):
        """Test sale with insufficient stock."""
        product = self.db_ops.create_product(
            name="Limited Coffee",
            price=3.00,
            category="Coffee",
            quantity=1
        )

        with pytest.raises(ValueError, match="Insufficient stock"):
            self.db_ops.create_sale(
                items=[{"name": "Limited Coffee", "quantity": 5}]
            )

class TestOrchestrator:
    """Test the main orchestrator."""

    def setup_method(self):
        """Set up test orchestrator."""
        self.engine = init_database(":memory:")
        self.session = get_session(self.engine)
        self.db_ops = DatabaseOperations(self.session)

        # Add test products
        self.db_ops.create_product("Test Latte", 5.00, "Coffee", quantity=100)
        self.db_ops.create_product("Test Cookie", 2.50, "Pastries", quantity=50)

        self.orchestrator = VoiceFlowOrchestrator(
            db_session=self.session,
            use_llm=False
        )

    def teardown_method(self):
        """Clean up after tests."""
        self.session.close()

    def test_process_sale_command(self):
        """Test processing a sale command."""
        result = self.orchestrator.process_command("sell 2 test lattes to Alice")

        assert result["success"]
        assert result["intent"] == "sale"
        assert "transaction_id" in result

    def test_process_inventory_check(self):
        """Test processing inventory check."""
        result = self.orchestrator.process_command("check inventory for test latte")

        assert result["success"]
        assert result["intent"] == "inventory_check"
        assert "100" in result["voice_feedback"]

    def test_process_unknown_command(self):
        """Test processing unknown command."""
        result = self.orchestrator.process_command("gibberish random text")

        assert result["intent"] == "unknown"
        assert result["confidence"] == 0.0

    def test_workflow_execution(self):
        """Test complete workflow execution."""
        # Test multiple commands in sequence
        commands = [
            "sell 1 test cookie",
            "check inventory for test cookie",
            "show today's sales"
        ]

        for command in commands:
            result = self.orchestrator.process_command(command)
            assert "response" in result
            assert "history" in result
            assert len(result["history"]) > 0

class TestInventoryAgent:
    """Test inventory agent."""

    def setup_method(self):
        """Set up test fixtures."""
        self.engine = init_database(":memory:")
        self.session = get_session(self.engine)
        self.db_ops = DatabaseOperations(self.session)
        self.inventory_agent = InventoryAgent(self.session)

        # Add test product
        self.test_product = self.db_ops.create_product(
            name="Test Product",
            price=10.00,
            category="Test",
            quantity=20,
            min_stock=5
        )

    def test_check_inventory(self):
        """Test checking inventory."""
        result = self.inventory_agent.check_inventory("Test Product")

        assert result["success"]
        assert result["product"]["quantity"] == 20
        assert not result["product"]["is_low_stock"]

    def test_add_inventory(self):
        """Test adding inventory."""
        result = self.inventory_agent.add_inventory("Test Product", 30)

        assert result["success"]
        assert result["product"]["new_quantity"] == 50

    def test_low_stock_detection(self):
        """Test low stock detection."""
        # Set quantity to low level
        self.db_ops.update_product_quantity(self.test_product.id, -16)

        result = self.inventory_agent.check_inventory("Test Product")
        assert result["product"]["is_low_stock"]

        alerts = self.inventory_agent.get_low_stock_alerts()
        assert alerts["count"] == 1

# Run tests with pytest
if __name__ == "__main__":
    pytest.main([__file__, "-v"])