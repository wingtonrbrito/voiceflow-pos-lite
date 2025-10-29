"""Database operations for CRUD functionality."""

from typing import List, Optional, Dict, Any
from datetime import datetime, timedelta
from sqlalchemy.orm import Session
from sqlalchemy import func, and_, or_
import uuid

from .models import Product, Customer, Sale, SaleItem, VoiceCommand

class DatabaseOperations:
    """Handle all database operations."""

    def __init__(self, session: Session):
        self.session = session

    # Product operations
    def create_product(self, name: str, price: float, category: str,
                       quantity: int = 0, min_stock: int = 10, **kwargs) -> Product:
        """Create a new product."""
        product = Product(
            name=name,
            price=price,
            category=category,
            quantity=quantity,
            min_stock=min_stock,
            **kwargs
        )
        self.session.add(product)
        self.session.commit()
        return product

    def get_product(self, product_id: int = None, name: str = None) -> Optional[Product]:
        """Get product by ID or name."""
        query = self.session.query(Product)
        if product_id:
            return query.filter_by(id=product_id).first()
        elif name:
            return query.filter(Product.name.ilike(f'%{name}%')).first()
        return None

    def get_all_products(self, category: str = None, active_only: bool = True) -> List[Product]:
        """Get all products, optionally filtered."""
        query = self.session.query(Product)
        if active_only:
            query = query.filter_by(is_active=True)
        if category:
            query = query.filter_by(category=category)
        return query.all()

    def update_product_quantity(self, product_id: int, quantity_change: int) -> Product:
        """Update product quantity (positive for add, negative for subtract)."""
        product = self.get_product(product_id=product_id)
        if product:
            product.quantity += quantity_change
            self.session.commit()
        return product

    def get_low_stock_products(self) -> List[Product]:
        """Get products with low stock."""
        return self.session.query(Product).filter(
            Product.quantity <= Product.min_stock
        ).all()

    # Customer operations
    def create_customer(self, name: str, email: str = None, phone: str = None) -> Customer:
        """Create a new customer."""
        customer = Customer(name=name, email=email, phone=phone)
        self.session.add(customer)
        self.session.commit()
        return customer

    def get_customer(self, customer_id: int = None, name: str = None) -> Optional[Customer]:
        """Get customer by ID or name."""
        query = self.session.query(Customer)
        if customer_id:
            return query.filter_by(id=customer_id).first()
        elif name:
            return query.filter(Customer.name.ilike(f'%{name}%')).first()
        return None

    # Sales operations
    def create_sale(self, items: List[Dict[str, Any]], customer_name: str = None,
                   customer_id: int = None, table_number: str = None,
                   payment_method: str = 'cash', notes: str = None) -> Sale:
        """
        Create a new sale transaction.
        items: List of dicts with product_id/name and quantity
        """
        # Generate transaction ID
        transaction_id = f"TXN-{datetime.now().strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

        # Calculate totals
        total_amount = 0
        sale_items = []

        for item in items:
            # Get product
            if 'product_id' in item:
                product = self.get_product(product_id=item['product_id'])
            else:
                product = self.get_product(name=item['name'])

            if not product:
                raise ValueError(f"Product not found: {item}")

            if product.quantity < item['quantity']:
                raise ValueError(f"Insufficient stock for {product.name}. Available: {product.quantity}")

            # Calculate subtotal
            subtotal = product.price * item['quantity']
            total_amount += subtotal

            # Create sale item
            sale_item = SaleItem(
                product_id=product.id,
                quantity=item['quantity'],
                unit_price=product.price,
                subtotal=subtotal
            )
            sale_items.append(sale_item)

            # Update inventory
            product.quantity -= item['quantity']

        # Calculate tax (assuming 10% tax rate)
        tax_amount = total_amount * 0.1
        total_with_tax = total_amount + tax_amount

        # Create sale
        sale = Sale(
            transaction_id=transaction_id,
            customer_id=customer_id,
            customer_name=customer_name,
            table_number=table_number,
            total_amount=total_with_tax,
            tax_amount=tax_amount,
            payment_method=payment_method,
            notes=notes,
            items=sale_items
        )

        self.session.add(sale)
        self.session.commit()
        return sale

    def get_sale(self, sale_id: int = None, transaction_id: str = None) -> Optional[Sale]:
        """Get sale by ID or transaction ID."""
        query = self.session.query(Sale)
        if sale_id:
            return query.filter_by(id=sale_id).first()
        elif transaction_id:
            return query.filter_by(transaction_id=transaction_id).first()
        return None

    def get_sales_by_date_range(self, start_date: datetime, end_date: datetime) -> List[Sale]:
        """Get sales within date range."""
        return self.session.query(Sale).filter(
            and_(Sale.created_at >= start_date, Sale.created_at <= end_date)
        ).all()

    def get_today_sales(self) -> List[Sale]:
        """Get today's sales."""
        today = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
        tomorrow = today + timedelta(days=1)
        return self.get_sales_by_date_range(today, tomorrow)

    # Analytics operations
    def get_sales_summary(self, start_date: datetime = None, end_date: datetime = None) -> Dict[str, Any]:
        """Get sales summary statistics."""
        query = self.session.query(Sale)

        if start_date and end_date:
            query = query.filter(and_(Sale.created_at >= start_date, Sale.created_at <= end_date))

        sales = query.all()

        if not sales:
            return {
                'total_sales': 0,
                'total_revenue': 0,
                'average_sale': 0,
                'num_transactions': 0
            }

        total_revenue = sum(sale.total_amount for sale in sales)

        return {
            'total_sales': len(sales),
            'total_revenue': total_revenue,
            'average_sale': total_revenue / len(sales),
            'num_transactions': len(sales)
        }

    def get_top_selling_products(self, limit: int = 10, days: int = 30) -> List[Dict[str, Any]]:
        """Get top selling products."""
        start_date = datetime.now() - timedelta(days=days)

        results = self.session.query(
            Product.name,
            func.sum(SaleItem.quantity).label('total_quantity'),
            func.sum(SaleItem.subtotal).label('total_revenue')
        ).join(
            SaleItem
        ).join(
            Sale
        ).filter(
            Sale.created_at >= start_date
        ).group_by(
            Product.id
        ).order_by(
            func.sum(SaleItem.quantity).desc()
        ).limit(limit).all()

        return [
            {
                'product_name': r[0],
                'quantity_sold': r[1],
                'revenue': r[2]
            }
            for r in results
        ]

    # Voice command logging
    def log_voice_command(self, raw_text: str, processed_intent: str = None,
                         confidence_score: float = None, execution_status: str = 'success',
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