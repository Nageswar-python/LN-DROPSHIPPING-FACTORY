from typing import Any

from backend.agent_contracts import AgentResult


SCORING_WEIGHTS = {
    "demand": 0.25,
    "competition": 0.15,
    "profit_potential": 0.25,
    "shipping_feasibility": 0.10,
    "supplier_reliability": 0.15,
    "risk_suitability": 0.10,
}


class ProductResearchAgent:

    def evaluate_product(
        self,
        product: dict[str, Any],
        task_id: str
    ) -> AgentResult:

        required = list(SCORING_WEIGHTS.keys())

        missing = [
            field for field in required
            if field not in product
        ]

        if missing:
            return AgentResult(
                task_id=task_id,
                agent_name="product_research",
                status="blocked",
                summary="Product evaluation needs more information.",
                data={"missing_fields": missing}
            )

        invalid = []

        for field in required:
            value = product[field]

            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not 1 <= value <= 10
            ):
                invalid.append(field)

        if invalid:
            return AgentResult(
                task_id=task_id,
                agent_name="product_research",
                status="blocked",
                summary="Scores must be numeric values between 1 and 10.",
                data={"invalid_fields": invalid}
            )

        total_score = sum(
            product[field] * weight
            for field, weight in SCORING_WEIGHTS.items()
        )

        if total_score >= 8:
            recommendation = "high_priority_research"
        elif total_score >= 6:
            recommendation = "further_research"
        else:
            recommendation = "low_priority"

        risk_flags = product.get("risk_flags", [])

        if not isinstance(risk_flags, list):
            return AgentResult(
                task_id=task_id,
                agent_name="product_research",
                status="blocked",
                summary="Risk flags must be provided as a list.",
                data={}
            )

        if product["risk_suitability"] <= 3:
            risk_flags = risk_flags + [
                "Low product risk suitability score"
            ]

        if risk_flags:
            recommendation = "manual_risk_review"

        report = {
            "product_name": product.get("name", "Unnamed product"),
            "weighted_score": round(total_score, 2),
            "recommendation": recommendation,
            "criteria_scores": {
                field: product[field]
                for field in required
            },
            "risk_flags": risk_flags,
            "evidence": product.get("evidence", {}),
            "scoring_note": (
                "Scores are supplied research assessments, "
                "not independently verified market facts."
            )
        }

        return AgentResult(
            task_id=task_id,
            agent_name="product_research",
            status="completed",
            summary=(
                f"Product evaluated: {report['product_name']} "
                f"with score {total_score:.2f}/10."
            ),
            data=report,
            requires_approval=True,
            approval_reason=(
                "Product research recommendation requires owner review."
            )
        )


if __name__ == "__main__":

    agent = ProductResearchAgent()

    sample_product = {
        "name": "Example Travel Organiser",
        "demand": 8,
        "competition": 6,
        "profit_potential": 8,
        "shipping_feasibility": 8,
        "supplier_reliability": 7,
        "risk_suitability": 9,
        "risk_flags": [],
        "evidence": {
            "source": "Illustrative test data",
            "verified": False
        }
    }

    result = agent.evaluate_product(
        sample_product,
        task_id="product-test-001"
    )

    print("PRODUCT RESEARCH REPORT")
    print(result.summary)
    print("Status:", result.status)
    print("Report:", result.data)
    print("Requires approval:", result.requires_approval)
