from typing import Any
from uuid import uuid4

from backend.agent_contracts import AgentResult


VALID_STATUSES = {
    "draft",
    "pending_approval",
    "approved",
    "published",
    "rejected",
    "archived",
}


class StoreManagementAgent:

    def create_product_draft(
        self,
        product: dict[str, Any],
        task_id: str
    ) -> AgentResult:

        required = [
            "name",
            "description",
            "category",
            "selling_price",
            "currency",
        ]

        missing = [
            field for field in required
            if field not in product or product[field] is None
            or (
                isinstance(product[field], str)
                and not product[field].strip()
            )
        ]

        if missing:
            return AgentResult(
                task_id=task_id,
                agent_name="store_management",
                status="blocked",
                summary="Product information is incomplete.",
                data={"missing_fields": missing}
            )

        price = product["selling_price"]

        if (
            isinstance(price, bool)
            or not isinstance(price, (int, float))
            or price <= 0
        ):
            return AgentResult(
                task_id=task_id,
                agent_name="store_management",
                status="blocked",
                summary="Selling price must be greater than zero.",
                data={"invalid_fields": ["selling_price"]}
            )

        if not isinstance(product["currency"], str):
            return AgentResult(
                task_id=task_id,
                agent_name="store_management",
                status="blocked",
                summary="Currency must be a text currency code.",
                data={"invalid_fields": ["currency"]}
            )

        if not product["currency"].strip():
            return AgentResult(
                task_id=task_id,
                agent_name="store_management",
                status="blocked",
                summary="Currency cannot be empty.",
                data={"invalid_fields": ["currency"]}
            )

        draft = {
            "product_id": str(uuid4()),
            "name": product["name"].strip(),
            "description": product["description"].strip(),
            "category": product["category"].strip(),
            "selling_price": round(price, 2),
            "currency": product["currency"].strip().upper(),
            "images": product.get("images", []),
            "inventory_status": product.get(
                "inventory_status", "unknown"
            ),
            "status": "draft",
            "approval_required": True,
            "published": False,
        }

        return AgentResult(
            task_id=task_id,
            agent_name="store_management",
            status="completed",
            summary=f"Product draft created: {draft['name']}.",
            data=draft,
            requires_approval=True,
            approval_reason=(
                "Owner approval is required before product publication."
            )
        )

    def request_approval(
        self,
        draft: dict[str, Any],
        task_id: str
    ) -> AgentResult:

        if draft.get("status") != "draft":
            return AgentResult(
                task_id=task_id,
                agent_name="store_management",
                status="blocked",
                summary="Only draft products can request approval.",
                data={"current_status": draft.get("status")}
            )

        updated = dict(draft)
        updated["status"] = "pending_approval"

        return AgentResult(
            task_id=task_id,
            agent_name="store_management",
            status="completed",
            summary=(
                f"Approval requested for product: {updated['name']}."
            ),
            data=updated,
            requires_approval=True,
            approval_reason="Owner must review the product listing."
        )


if __name__ == "__main__":

    agent = StoreManagementAgent()

    sample_product = {
        "name": "Example Travel Organiser",
        "description": (
            "A sample travel organiser for testing our product catalogue."
        ),
        "category": "Travel Accessories",
        "selling_price": 21.58,
        "currency": "USD",
        "images": [],
        "inventory_status": "unknown",
    }

    result = agent.create_product_draft(
        sample_product,
        task_id="store-test-001"
    )

    print("STORE MANAGEMENT REPORT")
    print("Status:", result.status)
    print("Summary:", result.summary)
    print("Product:", result.data)
    print("Requires approval:", result.requires_approval)

    if result.status == "completed":
        approval = agent.request_approval(
            result.data,
            task_id="store-test-002"
        )

        print("APPROVAL REQUEST:")
        print(approval.data)
