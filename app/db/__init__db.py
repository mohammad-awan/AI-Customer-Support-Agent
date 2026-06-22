from app.db.database import Base, engine, SessionLocal
from app.db.models import Customer, Order


def init_db():
    Base.metadata.create_all(bind=engine)

    db = SessionLocal()

    try:
        existing_customer = db.query(Customer).filter(
            Customer.user_id == "user_123"
        ).first()

        if not existing_customer:
            customer = Customer(
                user_id="user_123",
                name="Test Customer",
                email="customer@example.com",
            )
            db.add(customer)
            db.commit()

        existing_order = db.query(Order).filter(
            Order.order_id == "ORD-1001"
        ).first()

        if not existing_order:
            orders = [
                Order(
                    order_id="ORD-1001",
                    user_id="user_123",
                    status="shipped",
                    tracking_number="TRK-778899",
                    estimated_delivery="2026-06-22",
                ),
                Order(
                    order_id="ORD-1002",
                    user_id="user_123",
                    status="processing",
                    tracking_number=None,
                    estimated_delivery="2026-06-25",
                ),
                Order(
                    order_id="ORD-1003",
                    user_id="user_123",
                    status="delivered",
                    tracking_number="TRK-445566",
                    estimated_delivery="2026-06-15",
                ),
            ]

            db.add_all(orders)
            db.commit()

    finally:
        db.close()