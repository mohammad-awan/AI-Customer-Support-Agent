from datetime import datetime

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.orm import relationship

from app.db.database import Base


class Customer(Base):
    __tablename__ = "customers"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=True)
    email = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    orders = relationship("Order", back_populates="customer")
    tickets = relationship("SupportTicket", back_populates="customer")


class Order(Base):
    __tablename__ = "orders"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(String, unique=True, index=True, nullable=False)
    user_id = Column(String, ForeignKey("customers.user_id"), nullable=False)
    status = Column(String, nullable=False)
    tracking_number = Column(String, nullable=True)
    estimated_delivery = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    customer = relationship("Customer", back_populates="orders")


class SupportTicket(Base):
    __tablename__ = "support_tickets"

    id = Column(Integer, primary_key=True, index=True)
    ticket_id = Column(String, unique=True, index=True, nullable=True)
    user_id = Column(String, ForeignKey("customers.user_id"), nullable=False)
    issue = Column(Text, nullable=False)
    status = Column(String, default="open")
    created_at = Column(DateTime, default=datetime.utcnow)
    customer = relationship("Customer", back_populates="tickets")


class AgentLog(Base):
    __tablename__ = "agent_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, nullable=False)
    message = Column(Text, nullable=False)
    intent = Column(String, nullable=True)
    confidence = Column(String, nullable=True)
    selected_tool = Column(String, nullable=True)
    action_taken = Column(String, nullable=True)
    requires_human_approval = Column(String, nullable=True)
    reply = Column(Text, nullable=True)
    raw_result = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)



class HumanApprovalRequest(Base):
    __tablename__ = "human_approval_requests"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(String, nullable=False)
    order_id = Column(String, nullable=True)
    action_type = Column(String, nullable=False)
    reason = Column(Text, nullable=True)
    status = Column(String, default="pending")
    # pending, approved, rejected

    agent_message = Column(Text, nullable=True)
    tool_result = Column(Text, nullable=True)
    reviewed_by = Column(String, nullable=True)
    review_note = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    reviewed_at = Column(DateTime, nullable=True)