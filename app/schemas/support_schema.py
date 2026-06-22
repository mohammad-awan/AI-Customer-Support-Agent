from pydantic import BaseModel, Field
from typing import Optional


class CustomerMessageRequest(BaseModel):
    user_id: str = Field(..., example="user_123")
    message: str = Field(..., example="Can I get a refund for ORD-1003?")
    order_id: Optional[str] = Field(None, example="ORD-1003")


class AgentResponse(BaseModel):
    intent: str
    confidence: Optional[float] = None

    selected_tool: Optional[str] = None
    tool_arguments: dict = Field(default_factory=dict)

    action_taken: str
    requires_human_approval: bool
    tool_error: Optional[str] = None

    approval_request_id: Optional[int] = None
    approval_status: Optional[str] = None

    reply: str
    classification: dict = Field(default_factory=dict)
    data: dict = Field(default_factory=dict)


class ApprovalUpdateRequest(BaseModel):
    reviewed_by: str = Field(..., example="admin_1")
    review_note: Optional[str] = Field(
        None,
        example="Refund approved after checking order details.",
    )