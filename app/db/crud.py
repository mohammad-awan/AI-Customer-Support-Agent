import json
from datetime import datetime

from app.db.database import SessionLocal
from app.db.models import AgentLog, HumanApprovalRequest


def save_agent_log(user_id: str, message: str, result: dict):
    db = SessionLocal()

    try:
        log = AgentLog(
            user_id=user_id,
            message=message,
            intent=result.get("intent"),
            confidence=str(result.get("confidence")),
            selected_tool=result.get("selected_tool"),
            action_taken=result.get("action_taken"),
            requires_human_approval=str(result.get("requires_human_approval")),
            reply=result.get("reply"),
            raw_result=json.dumps(result, default=str),
        )

        db.add(log)
        db.commit()
        db.refresh(log)

        return log

    finally:
        db.close()


def create_human_approval_request(
    user_id: str,
    order_id: str | None,
    action_type: str,
    reason: str,
    agent_message: str,
    tool_result: dict,
):
    db = SessionLocal()

    try:
        approval = HumanApprovalRequest(
            user_id=user_id,
            order_id=order_id,
            action_type=action_type,
            reason=reason,
            status="pending",
            agent_message=agent_message,
            tool_result=json.dumps(tool_result, default=str),
        )

        db.add(approval)
        db.commit()
        db.refresh(approval)

        return {
            "approval_request_id": approval.id,
            "status": approval.status,
            "action_type": approval.action_type,
            "order_id": approval.order_id,
        }

    finally:
        db.close()


def list_human_approval_requests():
    db = SessionLocal()

    try:
        approvals = (
            db.query(HumanApprovalRequest)
            .order_by(HumanApprovalRequest.created_at.desc())
            .all()
        )

        return [
            {
                "id": approval.id,
                "user_id": approval.user_id,
                "order_id": approval.order_id,
                "action_type": approval.action_type,
                "reason": approval.reason,
                "status": approval.status,
                "agent_message": approval.agent_message,
                "reviewed_by": approval.reviewed_by,
                "review_note": approval.review_note,
                "created_at": str(approval.created_at),
                "reviewed_at": str(approval.reviewed_at) if approval.reviewed_at else None,
            }
            for approval in approvals
        ]

    finally:
        db.close()


def update_human_approval_request(
    approval_id: int,
    status: str,
    reviewed_by: str,
    review_note: str | None = None,
):
    db = SessionLocal()

    try:
        approval = (
            db.query(HumanApprovalRequest)
            .filter(HumanApprovalRequest.id == approval_id)
            .first()
        )

        if not approval:
            return {
                "found": False,
                "message": f"No approval request found with ID {approval_id}.",
            }

        approval.status = status
        approval.reviewed_by = reviewed_by
        approval.review_note = review_note
        approval.reviewed_at = datetime.utcnow()

        db.commit()
        db.refresh(approval)

        return {
            "found": True,
            "id": approval.id,
            "status": approval.status,
            "reviewed_by": approval.reviewed_by,
            "review_note": approval.review_note,
        }

    finally:
        db.close()