from typing import Any

from backend.agent_contracts import AgentResult


SUPPLIER_WEIGHTS = {
    "product_cost_score": 0.20,
    "shipping_cost_score": 0.15,
    "delivery_speed_score": 0.15,
    "reliability_score": 0.25,
    "return_policy_score": 0.10,
    "destination_coverage_score": 0.10,
    "compliance_documentation_score": 0.05,
}


class SupplierIntelligenceAgent:

    def evaluate_supplier(
        self,
        supplier: dict[str, Any],
        task_id: str
    ) -> AgentResult:

        required = list(SUPPLIER_WEIGHTS)

        missing = [field for field in required if field not in supplier]

        for field in (
            "product_cost_amount",
            "shipping_cost_amount",
            "currency",
            "destination_country",
            "evidence"
        ):
            if field not in supplier:
                missing.append(field)

        if missing:
            return AgentResult(
                task_id=task_id,
                agent_name="supplier_intelligence",
                status="blocked",
                summary="Supplier information is incomplete.",
                data={"missing_fields": missing}
            )

        invalid = []

        for field in required:
            value = supplier[field]
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not 1 <= value <= 10
            ):
                invalid.append(field)

        for field in ("product_cost_amount", "shipping_cost_amount"):
            value = supplier[field]
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or value < 0
            ):
                invalid.append(field)

        if invalid:
            return AgentResult(
                task_id=task_id,
                agent_name="supplier_intelligence",
                status="blocked",
                summary="Supplier data contains invalid values.",
                data={"invalid_fields": invalid}
            )

        if not isinstance(supplier["evidence"], dict):
            return AgentResult(
                task_id=task_id,
                agent_name="supplier_intelligence",
                status="blocked",
                summary="Supplier evidence must be a dictionary.",
                data={}
            )

        total_score = sum(
            supplier[field] * weight
            for field, weight in SUPPLIER_WEIGHTS.items()
        )

        landed_cost = (
            supplier["product_cost_amount"]
            + supplier["shipping_cost_amount"]
        )

        evidence = supplier["evidence"]
        risk_flags = []

        if evidence.get("verified") is not True:
            risk_flags.append(
                "Supplier evidence is not independently verified"
            )

        if supplier["reliability_score"] <= 4:
            risk_flags.append("Low supplier reliability score")

        if supplier["compliance_documentation_score"] <= 3:
            risk_flags.append("Insufficient compliance documentation score")

        report = {
            "supplier_name": supplier.get("name", "Unnamed supplier"),
            "product_name": supplier.get("product_name", "Unknown product"),
            "destination_country": supplier["destination_country"],
            "currency": supplier["currency"],
            "product_cost": supplier["product_cost_amount"],
            "shipping_cost": supplier["shipping_cost_amount"],
            "estimated_landed_cost": round(landed_cost, 2),
            "weighted_score": round(total_score, 2),
            "recommendation": (
                "manual_supplier_review"
                if risk_flags
                else "candidate_for_owner_review"
            ),
            "criteria_scores": {
                field: supplier[field] for field in required
            },
            "delivery_days": supplier.get("delivery_days"),
            "return_policy": supplier.get("return_policy_text"),
            "risk_flags": risk_flags,
            "evidence": evidence,
            "scoring_note": (
                "Scores are research assessments, not verified "
                "supplier performance."
            )
        }

        return AgentResult(
            task_id=task_id,
            agent_name="supplier_intelligence",
            status="completed",
            summary=(
                f"Supplier evaluated: {report['supplier_name']} "
                f"with score {total_score:.2f}/10."
            ),
            data=report,
            requires_approval=True,
            approval_reason=(
                "Supplier selection requires owner verification and approval."
            )
        )


if __name__ == "__main__":

    agent = SupplierIntelligenceAgent()

    sample_supplier = {
        "name": "Example Supplier A",
        "product_name": "Travel Organiser",
        "product_cost_amount": 8.00,
        "shipping_cost_amount": 3.00,
        "currency": "USD",
        "destination_country": "USA",
        "delivery_days": 8,
        "return_policy_text": "30-day return policy claimed",
        "product_cost_score": 8,
        "shipping_cost_score": 7,
        "delivery_speed_score": 8,
        "reliability_score": 8,
        "return_policy_score": 7,
        "destination_coverage_score": 9,
        "compliance_documentation_score": 8,
        "evidence": {
            "source": "Illustrative test data",
            "verified": False
        }
    }

    result = agent.evaluate_supplier(
        sample_supplier,
        task_id="supplier-test-001"
    )

    print("SUPPLIER INTELLIGENCE REPORT")
    print(result.summary)
    print("Status:", result.status)
    print("Report:", result.data)
    print("Requires approval:", result.requires_approval)
