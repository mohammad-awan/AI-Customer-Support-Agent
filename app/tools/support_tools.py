from typing import Dict

from app.db.database import SessionLocal
from app.db.models import Customer, Order, SupportTicket
from app.rag.refund_policy_rag import answer_refund_policy_question


def get_order_status(order_id: str) -> Dict:
    db = SessionLocal()

    try:
        order = db.query(Order).filter(Order.order_id == order_id).first()

        if not order:
            return {
                "found": False,
                "message": f"No order found with order ID {order_id}.",
            }

        return {
            "found": True,
            "order": {
                "order_id": order.order_id,
                "status": order.status,
                "tracking_number": order.tracking_number,
                "estimated_delivery": order.estimated_delivery,
            },
        }

    finally:
        db.close()


def create_support_ticket(user_id: str, issue: str) -> Dict:
    db = SessionLocal()

    try:
        customer = db.query(Customer).filter(Customer.user_id == user_id).first()

        if not customer:
            customer = Customer(
                user_id=user_id,
                name=None,
                email=None,
            )
            db.add(customer)
            db.commit()

        ticket = SupportTicket(
            user_id=user_id,
            issue=issue,
            status="open",
        )

        db.add(ticket)
        db.commit()
        db.refresh(ticket)

        ticket.ticket_id = f"TICKET-{ticket.id:04d}"

        db.commit()
        db.refresh(ticket)

        return {
            "ticket_id": ticket.ticket_id,
            "user_id": ticket.user_id,
            "issue": ticket.issue,
            "status": ticket.status,
            "message": "Support ticket created successfully.",
        }

    finally:
        db.close()


def check_refund_policy(order_id: str, message: str = "") -> Dict:
    db = SessionLocal()

    try:
        order = db.query(Order).filter(Order.order_id == order_id).first()

        if not order:
            return {
                "order_id": order_id,
                "found": False,
                "answer": (
                    f"No order was found with order ID {order_id}, "
                    "so refund eligibility cannot be checked."
                ),
                "sources": [],
                "guardrail_triggered": False,
                "requires_human_approval": False,
            }

        question = message or f"Can I get a refund for {order_id}?"

        rag_result = answer_refund_policy_question(
            question=question,
            order_id=order_id,
        )

        return {
            "order_id": order.order_id,
            "found": True,
            "order_status": order.status,
            "answer": rag_result.get(
                "answer",
                "Refund policy information is not available.",
            ),
            "sources": rag_result.get("sources", []),
            "guardrail_triggered": rag_result.get("guardrail_triggered", False),
            "requires_human_approval": True,
        }

    finally:
        db.close()


def draft_customer_reply(message: str) -> Dict:
    return {
        "reply": (
            "Thank you for contacting support. "
            f"We received your message: '{message}'. "
            "Our team will help you shortly."
        )
    }