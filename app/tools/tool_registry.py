from typing import Callable, Dict, Any, Optional

from pydantic import BaseModel, Field

from app.tools.support_tools import (
    get_order_status,
    create_support_ticket,
    check_refund_policy,
    draft_customer_reply,
)


class GetOrderStatusArgs(BaseModel):
    order_id: str = Field(..., description="Customer order ID, example: ORD-1001")


class CreateSupportTicketArgs(BaseModel):
    user_id: str = Field(..., description="Customer/user ID")
    issue: str = Field(..., description="Customer issue or complaint message")


class CheckRefundPolicyArgs(BaseModel):
    order_id: str = Field(..., description="Customer order ID, example: ORD-1001")
    message: str = Field("", description="Original customer refund question")


class DraftCustomerReplyArgs(BaseModel):
    message: str = Field(..., description="Customer message")


class ToolExecutionResult(BaseModel):
    success: bool
    tool_name: str
    result: Dict[str, Any] = Field(default_factory=dict)
    error: Optional[str] = None


TOOL_REGISTRY: Dict[str, Dict[str, Any]] = {
    "get_order_status": {
        "description": "Use this tool when customer asks about order status, tracking, shipping, or delivery.",
        "function": get_order_status,
        "args_schema": GetOrderStatusArgs,
    },
    "create_support_ticket": {
        "description": "Use this tool when customer reports an issue, complaint, damaged product, broken product, or missing item.",
        "function": create_support_ticket,
        "args_schema": CreateSupportTicketArgs,
    },
    "check_refund_policy": {
        "description": "Use this tool when customer asks about refund, return, cancellation, or money back policy.",
        "function": check_refund_policy,
        "args_schema": CheckRefundPolicyArgs,
    },
    "draft_customer_reply": {
        "description": "Use this tool for general support messages and greetings.",
        "function": draft_customer_reply,
        "args_schema": DraftCustomerReplyArgs,
    },
}


def execute_tool(tool_name: str, arguments: Dict[str, Any]) -> ToolExecutionResult:
    tool = TOOL_REGISTRY.get(tool_name)

    if not tool:
        return ToolExecutionResult(
            success=False,
            tool_name=tool_name,
            result={},
            error=f"Tool '{tool_name}' is not registered.",
        )

    args_schema = tool["args_schema"]
    tool_function: Callable = tool["function"]

    try:
        validated_args = args_schema(**arguments)

        if hasattr(validated_args, "model_dump"):
            validated_data = validated_args.model_dump()
        else:
            validated_data = validated_args.dict()

        result = tool_function(**validated_data)

        return ToolExecutionResult(
            success=True,
            tool_name=tool_name,
            result=result,
            error=None,
        )

    except Exception as error:
        print("=" * 80)
        print(f"TOOL EXECUTION FAILED: {tool_name}")
        print(f"ARGUMENTS: {arguments}")
        print(f"ERROR: {error}")
        print("=" * 80)

        return ToolExecutionResult(
            success=False,
            tool_name=tool_name,
            result={},
            error=str(error),
        )