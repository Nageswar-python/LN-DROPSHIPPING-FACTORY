from typing import Any

from backend.agent_contracts import AgentResult


VALID_STATUSES = {
    "order_received",
    "awaiting_supplier",
    "supplier_confirmed",
    "shipped",
    "delivered",
    "delayed",
    "cancelled",
    "issue_reported",
}


class OperationsAgent:

    def create_order(
        self,
        order: dict[str, Any],
        task_id: str
    ) -> AgentResult:

        required = [
            "order_id",
            "product_name",
            "quantity",
            "customer_country",
            "supplier_name",
        ]

        missing = [
            field for field in required
            if field not in order
            or order[field] is None
            or (
                isinstance(order[field], str)
                and not order[field].strip()
            )
        ]

        if missing:
            return AgentResult(
                task_id=task_id,
                agent_name="operations",
                status="blocked",
                summary="Order information is incomplete.",
                data={"missing_fields": missing}
            )

        quantity = order["quantity"]

        if (
            isinstance(quantity, bool)
            or not isinstance(quantity, int)
            or quantity <= 0
        ):
            return AgentResult(
                task_id=task_id,
                agent_name="operations",
                status="blocked",
                summary="Order quantity must be a positive integer.",
                data={"invalid_fields": ["quantity"]}
            )

        record = {
            "order_id": order["order_id"],
            "product_name": order["product_name"],
            "quantity": quantity,
            "customer_country": order["customer_country"],
            "supplier_name": order["supplier_name"],
            "status": "order_received",
            "tracking_number": None,
            "carrier": None,
            "delivery_status": "not_shipped",
            "issues": [],
            "requires_owner_approval": True,
        }

        return AgentResult(
            task_id=task_id,
            agent_name="operations",
            status="completed",
            summary=f"Order {record['order_id']} registered.",
            data=record,
            requires_approval=True,
            approval_reason=(
                "Supplier fulfilment and financial actions require owner approval."
            )
        )

    def update_order_status(
        self,
        order: dict[str, Any],
        new_status: str,
        task_id: str
    ) -> AgentResult:

        if new_status not in VALID_STATUSES:
            return AgentResult(
                task_id=task_id,
                agent_name="operations",
                status="blocked",
                summary="Invalid order status.",
                data={"valid_statuses": sorted(VALID_STATUSES)}
            )

        allowed_transitions = {
            "order_received": {"awaiting_supplier"},
            "awaiting_supplier": {"supplier_confirmed"},
            "supplier_confirmed": {"shipped"},
            "shipped": {"delivered", "delayed", "issue_reported"},
            "delayed": {"shipped", "issue_reported", "cancelled"},
            "issue_reported": {"shipped", "cancelled"},
            "delivered": set(),
            "cancelled": set(),
        }

        current = order.get("status")

        if new_status not in allowed_transitions.get(current, set()):
            return AgentResult(
                task_id=task_id,
                agent_name="operations",
                status="blocked",
                summary="Order status transition is not allowed.",
                data={
                    "current_status": current,
                    "requested_status": new_status,
                }
            )

        updated = dict(order)
        updated["status"] = new_status

        if new_status == "shipped":
            updated["delivery_status"] = "in_transit"

        elif new_status == "delivered":
            updated["delivery_status"] = "delivered"

        elif new_status == "delayed":
            updated["delivery_status"] = "delayed"

        if new_status in {"delayed", "issue_reported"}:
            updated["issues"] = list(updated.get("issues", []))
            updated["issues"].append(
                f"Order requires attention: {new_status}"
            )

        return AgentResult(
            task_id=task_id,
            agent_name="operations",
            status="completed",
            summary=(
                f"Order {updated['order_id']} updated to {new_status}."
            ),
            data=updated,
            requires_approval=(
                new_status == "cancelled"
            ),
            approval_reason=(
                "Owner approval is required for cancellation."
                if new_status == "cancelled"
                else None
            )
        )


if __name__ == "__main__":

    agent = OperationsAgent()

    sample_order = {
        "order_id": "LN-TEST-001",
        "product_name": "Example Travel Organiser",
        "quantity": 2,
        "customer_country": "USA",
        "supplier_name": "Example Supplier A",
    }

    result = agent.create_order(
        sample_order,
        task_id="operations-test-001"
    )

    print("OPERATIONS AGENT REPORT")
    print("STATUS:", result.status)
    print("ORDER:", result.data)

    if result.status == "completed":

        next_result = agent.update_order_status(
            result.data,
            "awaiting_supplier",
            task_id="operations-test-002"
        )

        print("UPDATED ORDER:")
        print(next_result.data)
