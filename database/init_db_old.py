"""Initialize database with sample data."""

import os
import sys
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

    # Create product categories and products
    products_data = [
        # Coffee & Hot Beverages
        {"name": "Espresso", "price": 2.99, "category": "Coffee", "quantity": 100, "min_stock": 20},
        {"name": "Americano", "price": 3.49, "category": "Coffee", "quantity": 100, "min_stock": 20},
        {"name": "Latte", "price": 4.99, "category": "Coffee", "quantity": 100, "min_stock": 20},
        {"name": "Cappuccino", "price": 4.49, "category": "Coffee", "quantity": 100, "min_stock": 20},
        {"name": "Macchiato", "price": 5.49, "category": "Coffee", "quantity": 100, "min_stock": 20},
        {"name": "Mocha", "price": 5.99, "category": "Coffee", "quantity": 100, "min_stock": 20},
        {"name": "Hot Chocolate", "price": 3.99, "category": "Coffee", "quantity": 80, "min_stock": 15},

        # Cold Beverages
        {"name": "Iced Coffee", "price": 3.99, "category": "Cold Drinks", "quantity": 80, "min_stock": 15},
        {"name": "Iced Latte", "price": 5.49, "category": "Cold Drinks", "quantity": 80, "min_stock": 15},
        {"name": "Frappuccino", "price": 6.49, "category": "Cold Drinks", "quantity": 60, "min_stock": 10},
        {"name": "Smoothie", "price": 6.99, "category": "Cold Drinks", "quantity": 50, "min_stock": 10},
        {"name": "Fresh Orange Juice", "price": 4.99, "category": "Cold Drinks", "quantity": 40, "min_stock": 10},
        {"name": "Lemonade", "price": 3.49, "category": "Cold Drinks", "quantity": 60, "min_stock": 15},
        {"name": "Iced Tea", "price": 2.99, "category": "Cold Drinks", "quantity": 70, "min_stock": 15},

        # Food Items
        {"name": "Croissant", "price": 3.99, "category": "Pastries", "quantity": 30, "min_stock": 10},
        {"name": "Blueberry Muffin", "price": 3.49, "category": "Pastries", "quantity": 25, "min_stock": 10},
        {"name": "Chocolate Chip Cookie", "price": 2.49, "category": "Pastries", "quantity": 40, "min_stock": 15},
        {"name": "Bagel with Cream Cheese", "price": 4.99, "category": "Food", "quantity": 20, "min_stock": 8},
        {"name": "Avocado Toast", "price": 8.99, "category": "Food", "quantity": 15, "min_stock": 5},
        {"name": "Chicken Sandwich", "price": 9.99, "category": "Food", "quantity": 20, "min_stock": 8},
        {"name": "Caesar Salad", "price": 7.99, "category": "Food", "quantity": 15, "min_stock": 5},
        {"name": "Cheese Panini", "price": 8.49, "category": "Food", "quantity": 18, "min_stock": 6},

        # Retail Items
        {"name": "Coffee Beans (1lb)", "price": 14.99, "category": "Retail", "quantity": 20, "min_stock": 5},
        {"name": "Travel Mug", "price": 19.99, "category": "Retail", "quantity": 15, "min_stock": 5},
        {"name": "Gift Card $25", "price": 25.00, "category": "Retail", "quantity": 50, "min_stock": 10},
    ]

    # Add products to database
    for product_info in products_data:
        try:
            product = db_ops.create_product(**product_info)
            print(f"  Added product: {product.name}")
        except Exception as e:
            print(f"  Error adding product {product_info['name']}: {e}")

    # Create sample customers
    customers_data = [
        {"name": "John Doe", "email": "john.doe@email.com", "phone": "555-0100"},
        {"name": "Jane Smith", "email": "jane.smith@email.com", "phone": "555-0101"},
        {"name": "Bob Johnson", "email": "bob.j@email.com", "phone": "555-0102"},
        {"name": "Alice Brown", "email": "alice.b@email.com", "phone": "555-0103"},
        {"name": "Charlie Wilson", "email": "charlie.w@email.com", "phone": "555-0104"},
    ]

    for customer_info in customers_data:
        try:
            customer = db_ops.create_customer(**customer_info)
            print(f"  Added customer: {customer.name}")
        except Exception as e:
            print(f"  Error adding customer {customer_info['name']}: {e}")

    # Create sample sales
    sample_sales = [
        {
            "items": [
                {"name": "Latte", "quantity": 2},
                {"name": "Croissant", "quantity": 1}
            ],
            "customer_name": "John Doe",
            "payment_method": "credit_card"
        },
        {
            "items": [
                {"name": "Americano", "quantity": 1},
                {"name": "Bagel with Cream Cheese", "quantity": 1}
            ],
            "customer_name": "Jane Smith",
            "table_number": "5",
            "payment_method": "cash"
        },
        {
            "items": [
                {"name": "Smoothie", "quantity": 3},
                {"name": "Caesar Salad", "quantity": 2}
            ],
            "table_number": "Table 3",
            "payment_method": "cash"
        }
    ]

    for sale_info in sample_sales:
        try:
            sale = db_ops.create_sale(**sale_info)
            print(f"  Created sale: {sale.transaction_id}")
        except Exception as e:
            print(f"  Error creating sale: {e}")

    # Create sample voice commands
    voice_commands = [
        {
            "raw_text": "sell two lattes to john",
            "processed_intent": "create_sale",
            "confidence_score": 0.95,
            "execution_status": "success",
            "response_text": "Sale completed: 2 Lattes sold to John",
            "processing_time_ms": 1250
        },
        {
            "raw_text": "check inventory for coffee",
            "processed_intent": "check_inventory",
            "confidence_score": 0.88,
            "execution_status": "success",
            "response_text": "Coffee inventory: Espresso (100), Americano (100), Latte (98)",
            "processing_time_ms": 890
        },
        {
            "raw_text": "what's our best selling item",
            "processed_intent": "analytics_query",
            "confidence_score": 0.92,
            "execution_status": "success",
            "response_text": "Best selling item today is Latte with 5 units sold",
            "processing_time_ms": 2100
        }
    ]

    for cmd_info in voice_commands:
        try:
            cmd = db_ops.log_voice_command(**cmd_info)
            print(f"  Logged voice command: {cmd.raw_text[:30]}...")
        except Exception as e:
            print(f"  Error logging voice command: {e}")

    session.commit()
    session.close()
    print("\nDatabase seeded successfully!")

if __name__ == "__main__":
    seed_database()