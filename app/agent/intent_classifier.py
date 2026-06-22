import json
import re
from typing import Literal, Optional
from openai import OpenAI
from pydantic import BaseModel, Field, ValidationError

from ..core.config import settings


class IntentClassification(BaseModel):
    intent: Literal[
        "order_status",
        "refund_policy",
        "create_ticket",
        "general_support",
    ]

    confidence: float = Field(..., ge=0, le=1)
    order_id: Optional[str] = None
    requires_order_id: bool
    is_risky: bool
    reason: str




INTENT_JSON_SCHEMA = {
    "type": "object",
    "additionalProperties": False,
    "properties": {
        "intent": {
            "type": "string",
            "enum": [
                "order_status",
                "refund_policy",
                "create_ticket",
                "general_support",
            ],
        },
        "confidence": {
            "type": "number",
            "minimum": 0,
            "maximum": 1,
        },
        "order_id": {
            "type": ["string", "null"],
            "description": "Order ID like ORD-1001 if present. Otherwise null.",
        },
        "requires_order_id": {
            "type": "boolean",
        },
        "is_risky": {
            "type": "boolean",
            "description": "True for refund, cancellation, payment, or account-sensitive actions.",
        },
        "reason": {
            "type": "string",
        },
    },
    "required": [
        "intent",
        "confidence",
        "order_id",
        "requires_order_id",
        "is_risky",
        "reason",
    ],
}


def extract_order_id(text: str) -> Optional[str]:
    match = re.search(r"ORD-\d+", text.upper())
    if match:
        return match.group(0)
    return None



def fallback_intent_classifier(message: str) -> IntentClassification:
    """
    Backup classifier.
    This keeps your project working even if OpenAI API key is missing
    or API call fails.
    """

    text = message.lower()
    order_id = extract_order_id(message)

    if "where is my order" in text or "order status" in text or "track" in text:
        return IntentClassification(
            intent="order_status",
            confidence=0.75,
            order_id=order_id,
            requires_order_id=True,
            is_risky=False,
            reason="Rule-based fallback detected an order tracking request.",
        )

    if "refund" in text or "money back" in text or "return" in text:
        return IntentClassification(
            intent="refund_policy",
            confidence=0.75,
            order_id=order_id,
            requires_order_id=True,
            is_risky=True,
            reason="Rule-based fallback detected a refund or return request.",
        )

    if (
        "complaint" in text
        or "not working" in text
        or "issue" in text
        or "problem" in text
        or "broken" in text
        or "damaged" in text
    ):
        return IntentClassification(
            intent="create_ticket",
            confidence=0.75,
            order_id=order_id,
            requires_order_id=False,
            is_risky=False,
            reason="Rule-based fallback detected a customer issue.",
        )

    return IntentClassification(
        intent="general_support",
        confidence=0.65,
        order_id=order_id,
        requires_order_id=False,
        is_risky=False,
        reason="Rule-based fallback detected a general support message.",
    )


def classify_customer_intent(message: str) -> IntentClassification:
    """
    AI-based structured JSON intent classifier.
    Falls back to rule-based classifier if OpenAI is not configured.
    """

    if not settings.OPENAI_API_KEY:
        return fallback_intent_classifier(message)

    client = OpenAI(api_key=settings.OPENAI_API_KEY)

    system_prompt = """
You are an intent classification engine for a customer support AI agent.

Classify the customer's message into exactly one intent:

1. order_status
- Customer asks where order is
- Customer asks tracking status
- Customer asks delivery status

2. refund_policy
- Customer asks about refund
- Customer asks about return
- Customer asks for money back
- Customer asks if they can cancel/refund

3. create_ticket
- Customer reports a problem
- Product is broken, damaged, missing, not working
- Customer has complaint

4. general_support
- Greetings
- General questions
- Anything that does not fit above

Rules:
- Extract order_id if present. Example: ORD-1001.
- Refunds, cancellations, payments, and account-sensitive actions are risky.
- If intent needs order_id but no order_id is present, requires_order_id must be true.
- Return only valid JSON matching the schema.
"""
    try:
        response = client.chat.completions.create(
            model=settings.OPENAI_MODEL,
            temperature=0,
            messages=[
                {
                    "role": "system",
                    "content": system_prompt,
                },
                {
                    "role": "user",
                    "content": message,
                },
            ],
            response_format={
                "type": "json_schema",
                "json_schema": {
                    "name": "customer_support_intent_classification",
                    "strict": True,
                    "schema": INTENT_JSON_SCHEMA,
                },
            },
        )

        content = response.choices[0].message.content
        parsed_data = json.loads(content)

        return IntentClassification(**parsed_data)

    except (json.JSONDecodeError, ValidationError, Exception):
        return fallback_intent_classifier(message)



def model_to_dict(model: BaseModel) -> dict:
    """
    Supports both Pydantic v1 and v2.
    """
    if hasattr(model, "model_dump"):
        return model.model_dump()

    return model.dict()
