from typing import Any

from backend.agent_contracts import AgentResult


CATEGORIES = {
    "order_status",
    "shipping_delay",
    "product_question",
    "damaged_product",
    "refund_request",
    "cancellation_request",
    "complaint",
    "other",
}


class CustomerSupportAgent:

    def classify_message(self, message: str) -> str:

        text = message.lower()

        if any(word in text for word in (
            "refund", "money back", "return my money"
        )):
            return "refund_request"

        if any(word in text for word in (
            "cancel", "cancellation"
        )):
            return "cancellation_request"

        if any(word in text for word in (
            "damaged", "broken", "defective"
        )):
            return "damaged_product"

        if any(word in text for word in (
            "late", "delay", "not arrived", "not delivered"
        )):
            return "shipping_delay"

        if any(word in text for word in (
            "tracking", "where is my order", "order status"
        )):
            return "order_status"

        if any(word in text for word in (
            "complaint", "unhappy", "disappointed", "terrible"
        )):
            return "complaint"

        if any(word in text for word in (
            "size", "colour", "color", "material", "product"
        )):
            return "product_question"

        return "other"

    def handle_message(
        self,
        customer: dict[str, Any],
        task_id: str
    ) -> AgentResult:

        message = customer.get("message")

        if not isinstance(message, str) or not message.strip():

            return AgentResult(
                task_id=task_id,
                agent_name="customer_support",
                status="blocked",
                summary="Customer message is missing.",
                data={"missing_fields": ["message"]}
            )

        category = self.classify_message(message)

        sensitive_categories = {
            "refund_request",
            "cancellation_request",
            "damaged_product",
            "complaint",
        }

        requires_approval = category in sensitive_categories

        responses = {
            "order_status": (
                "Thank you for contacting us. We can help you check "
                "your order status. Please share your order reference."
            ),
            "shipping_delay": (
                "We're sorry your order has not arrived as expected. "
                "We'll review the shipment information and provide "
                "an update."
            ),
            "product_question": (
                "Thank you for your interest. Please tell us which "
                "product detail you'd like us to clarify."
            ),
            "damaged_product": (
                "We're sorry to hear that your product may have "
                "arrived damaged. Please share your order reference "
                "and photos so our team can review the issue."
            ),
            "refund_request": (
                "Thank you for contacting us about a refund. "
                "We'll review your order and the applicable return "
                "policy before confirming the next steps."
            ),
            "cancellation_request": (
                "We've received your cancellation request. "
                "We'll check the order status and applicable policy "
                "before confirming whether cancellation is possible."
            ),
            "complaint": (
                "We're sorry to hear about your experience. "
                "Your concern deserves attention, and we'll review "
                "the details carefully."
            ),
            "other": (
                "Thank you for contacting us. Our support team "
                "will review your message and help you."
            ),
        }

        record = {
            "customer_reference": customer.get(
                "customer_reference", "not_provided"
            ),
            "category": category,
            "original_message": message.strip(),
            "response_draft": responses[category],
            "priority": (
                "high" if requires_approval else "normal"
            ),
            "status": "pending_review",
            "requires_approval": True,
            "approved": False,
            "sent": False,
        }

        return AgentResult(
            task_id=task_id,
            agent_name="customer_support",
            status="completed",
            summary=(
                f"Customer message classified as {category}."
            ),
            data=record,
            requires_approval=True,
            approval_reason=(
                "Customer response must be reviewed before sending."
            )
        )


if __name__ == "__main__":

    agent = CustomerSupportAgent()

    sample_customer = {
        "customer_reference": "CUSTOMER-TEST-001",
        "message": (
            "My order has not arrived and I want a refund."
        )
    }

    result = agent.handle_message(
        sample_customer,
        task_id="support-test-001"
    )

    print("CUSTOMER SUPPORT REPORT")
    print("STATUS:", result.status)
    print("SUMMARY:", result.summary)
    print("CUSTOMER CASE:", result.data)
    print("REQUIRES APPROVAL:", result.requires_approval)
