from fastapi import APIRouter

from app.schemas.support_schema import (
    CustomerMessageRequest,
    AgentResponse,
    ApprovalUpdateRequest,
)

from app.agent.support_graph import run_support_agent

from app.db.crud import (
    save_agent_log,
    list_human_approval_requests,
    update_human_approval_request,
)

router = APIRouter()


@router.post("/chat", response_model=AgentResponse)
def customer_support_chat(request: CustomerMessageRequest):
    result = run_support_agent(
        user_id=request.user_id,
        message=request.message,
        order_id=request.order_id,
    )

    save_agent_log(
        user_id=request.user_id,
        message=request.message,
        result=result,
    )

    return result


@router.get("/approvals")
def get_approval_requests():
    return {
        "items": list_human_approval_requests()
    }


@router.post("/approvals/{approval_id}/approve")
def approve_request(approval_id: int, request: ApprovalUpdateRequest):
    result = update_human_approval_request(
        approval_id=approval_id,
        status="approved",
        reviewed_by=request.reviewed_by,
        review_note=request.review_note,
    )

    return result


@router.post("/approvals/{approval_id}/reject")
def reject_request(approval_id: int, request: ApprovalUpdateRequest):
    result = update_human_approval_request(
        approval_id=approval_id,
        status="rejected",
        reviewed_by=request.reviewed_by,
        review_note=request.review_note,
    )

    return result