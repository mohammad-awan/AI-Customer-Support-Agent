from typing import TypedDict, Optional, Dict, Any

from langgraph.graph import StateGraph, START, END

from app.agent.intent_classifier import (
    classify_customer_intent,
    extract_order_id,
    model_to_dict,
)

from app.tools.tool_registry import execute_tool
from app.db.crud import create_human_approval_request


class SupportState(TypedDict, total=False):
    user_id: str
    message: str
    order_id: Optional[str]

    detected_order_id: Optional[str]
    intent: str
    confidence: float
    classification: Dict[str, Any]

    selected_tool: Optional[str]
    tool_arguments: Dict[str, Any]

    action_taken: str
    requires_human_approval: bool

    approval_request_id: Optional[int]
    approval_status: Optional[str]

    tool_result: Dict[str, Any]
    tool_error: Optional[str]

    reply: str
    data: Dict[str, Any]


def classify_intent_node(state: SupportState) -> SupportState:
    message = state["message"]
    provided_order_id = state.get("order_id")

    classification_model = classify_customer_intent(message)
    classification = model_to_dict(classification_model)

    detected_order_id = (
        provided_order_id
        or classification.get("order_id")
        or extract_order_id(message)
    )

    return {
        "intent": classification["intent"],
        "confidence": classification["confidence"],
        "classification": classification,
        "detected_order_id": detected_order_id,
        "requires_human_approval": classification.get("is_risky", False),
    }


def select_tool_node(state: SupportState) -> SupportState:
    intent = state.get("intent")
    user_id = state["user_id"]
    message = state["message"]
    order_id = state.get("detected_order_id")

    if intent == "order_status":
        if not order_id:
            return {
                "selected_tool": None,
                "tool_arguments": {},
                "action_taken": "missing_order_id",
                "requires_human_approval": False,
            }

        return {
            "selected_tool": "get_order_status",
            "tool_arguments": {
                "order_id": order_id,
            },
            "requires_human_approval": False,
        }

    if intent == "refund_policy":
        if not order_id:
            return {
                "selected_tool": None,
                "tool_arguments": {},
                "action_taken": "missing_order_id",
                "requires_human_approval": False,
            }

        return {
            "selected_tool": "check_refund_policy",
            "tool_arguments": {
                "order_id": order_id,
                "message": message,
            },
            "requires_human_approval": True,
        }

    if intent == "create_ticket":
        return {
            "selected_tool": "create_support_ticket",
            "tool_arguments": {
                "user_id": user_id,
                "issue": message,
            },
            "requires_human_approval": False,
        }

    return {
        "selected_tool": "draft_customer_reply",
        "tool_arguments": {
            "message": message,
        },
        "requires_human_approval": False,
    }


def tool_executor_node(state: SupportState) -> SupportState:
    selected_tool = state.get("selected_tool")
    tool_arguments = state.get("tool_arguments", {})

    if not selected_tool:
        return {
            "tool_result": {},
            "tool_error": None,
            "data": {},
        }

    execution = execute_tool(
        tool_name=selected_tool,
        arguments=tool_arguments,
    )

    if hasattr(execution, "model_dump"):
        execution_data = execution.model_dump()
    else:
        execution_data = execution.dict()

    return {
        "action_taken": selected_tool if execution.success else "tool_execution_failed",
        "tool_result": execution_data.get("result", {}),
        "tool_error": execution_data.get("error"),
        "data": execution_data,
    }


def human_approval_node(state: SupportState) -> SupportState:
    requires_approval = state.get("requires_human_approval", False)
    action_taken = state.get("action_taken")

    user_id = state["user_id"]
    order_id = state.get("detected_order_id")
    message = state["message"]
    tool_result = state.get("tool_result", {})

    tool_requires_approval = tool_result.get(
        "requires_human_approval",
        requires_approval,
    )

    if not requires_approval:
        return {
            "approval_request_id": None,
            "approval_status": None,
        }

    if not tool_requires_approval:
        return {
            "approval_request_id": None,
            "approval_status": None,
        }

    if action_taken in ["missing_order_id", "tool_execution_failed"]:
        return {
            "approval_request_id": None,
            "approval_status": None,
        }

    approval = create_human_approval_request(
        user_id=user_id,
        order_id=order_id,
        action_type=action_taken or "risky_action",
        reason="Customer refund-related request requires human approval before final action.",
        agent_message=message,
        tool_result=tool_result,
    )

    return {
        "approval_request_id": approval["approval_request_id"],
        "approval_status": approval["status"],
    }


def draft_reply_node(state: SupportState) -> SupportState:
    intent = state.get("intent")
    action_taken = state.get("action_taken")
    result = state.get("tool_result", {})
    tool_error = state.get("tool_error")

    approval_request_id = state.get("approval_request_id")
    approval_status = state.get("approval_status")

    if tool_error:
        return {
            "reply": (
                "Sorry, I could not complete this request right now. "
                "Please try again or contact support."
            )
        }

    if action_taken == "missing_order_id":
        if intent == "order_status":
            reply = "Please provide your order ID so I can check your order status."
        elif intent == "refund_policy":
            reply = "Please provide your order ID so I can check the refund policy for your order."
        else:
            reply = "Please provide your order ID so I can help you."

        return {
            "reply": reply,
        }

    if intent == "order_status":
        if not result.get("found"):
            reply = result.get("message", "No order found.")
        else:
            order = result["order"]
            tracking = order.get("tracking_number") or "not available yet"

            reply = (
                f"Your order {order['order_id']} is currently {order['status']}. "
                f"Tracking number: {tracking}. "
                f"Estimated delivery date: {order['estimated_delivery']}."
            )

        return {
            "reply": reply,
        }

    if intent == "refund_policy":
        answer = result.get(
            "answer",
            "Refund policy information is not available.",
        )

        if approval_request_id:
            reply = (
                f"{answer}\n\n"
                f"Your refund-related request has been sent for human approval. "
                f"Approval request ID: {approval_request_id}. "
                f"Current status: {approval_status}."
            )
        else:
            reply = answer

        return {
            "reply": reply,
        }

    if intent == "create_ticket":
        ticket_id = result.get("ticket_id", "N/A")

        reply = (
            f"I created a support ticket for your issue. "
            f"Your ticket ID is {ticket_id}."
        )

        return {
            "reply": reply,
        }

    reply = result.get(
        "reply",
        "Thank you for contacting support. Our team will help you shortly.",
    )

    return {
        "reply": reply,
    }


def build_support_graph():
    graph_builder = StateGraph(SupportState)

    graph_builder.add_node("classify_intent_node", classify_intent_node)
    graph_builder.add_node("select_tool_node", select_tool_node)
    graph_builder.add_node("tool_executor_node", tool_executor_node)
    graph_builder.add_node("human_approval_node", human_approval_node)
    graph_builder.add_node("draft_reply_node", draft_reply_node)

    graph_builder.add_edge(START, "classify_intent_node")
    graph_builder.add_edge("classify_intent_node", "select_tool_node")
    graph_builder.add_edge("select_tool_node", "tool_executor_node")
    graph_builder.add_edge("tool_executor_node", "human_approval_node")
    graph_builder.add_edge("human_approval_node", "draft_reply_node")
    graph_builder.add_edge("draft_reply_node", END)

    return graph_builder.compile()


support_graph = build_support_graph()


def run_support_agent(user_id: str, message: str, order_id: str | None = None):
    initial_state: SupportState = {
        "user_id": user_id,
        "message": message,
        "order_id": order_id,
        "requires_human_approval": False,
        "data": {},
    }

    final_state = support_graph.invoke(initial_state)

    return {
        "intent": final_state.get("intent", "unknown"),
        "confidence": final_state.get("confidence"),
        "selected_tool": final_state.get("selected_tool"),
        "tool_arguments": final_state.get("tool_arguments", {}),
        "action_taken": final_state.get("action_taken", "none"),
        "requires_human_approval": final_state.get("requires_human_approval", False),
        "tool_error": final_state.get("tool_error"),
        "approval_request_id": final_state.get("approval_request_id"),
        "approval_status": final_state.get("approval_status"),
        "reply": final_state.get("reply", ""),
        "classification": final_state.get("classification", {}),
        "data": final_state.get("data", {}),
    }