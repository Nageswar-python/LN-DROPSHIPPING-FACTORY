from typing import Any

from backend.agent_contracts import AgentResult


class MarketingAgent:

    def create_campaign(
        self,
        product: dict[str, Any],
        task_id: str
    ) -> AgentResult:

        required = [
            "name",
            "description",
            "target_audience",
            "main_benefit",
            "currency",
            "selling_price",
        ]

        missing = [
            field for field in required
            if field not in product
            or product[field] is None
            or (
                isinstance(product[field], str)
                and not product[field].strip()
            )
        ]

        if missing:
            return AgentResult(
                task_id=task_id,
                agent_name="marketing",
                status="blocked",
                summary="Marketing information is incomplete.",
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
                agent_name="marketing",
                status="blocked",
                summary="Product price must be greater than zero.",
                data={"invalid_fields": ["selling_price"]}
            )

        name = product["name"].strip()
        description = product["description"].strip()
        audience = product["target_audience"].strip()
        benefit = product["main_benefit"].strip()
        currency = product["currency"].strip().upper()

        if not currency:
            return AgentResult(
                task_id=task_id,
                agent_name="marketing",
                status="blocked",
                summary="Currency cannot be empty.",
                data={"invalid_fields": ["currency"]}
            )

        campaign = {
            "product_name": name,
            "target_audience": audience,
            "campaign_status": "draft",
            "product_promotion": {
                "headline": f"Discover {name}",
                "description": description,
                "main_benefit": benefit,
                "call_to_action": "Explore the product today."
            },
            "social_media": {
                "instagram": (
                    f"Looking for a better way to enjoy your routine? "
                    f"Discover {name}! {benefit} "
                    f"Explore it today. "
                    f"#Shopping #Lifestyle #LNWebSolutions"
                ),
                "facebook": (
                    f"Meet {name}. {benefit} "
                    f"Discover more about this product today."
                )
            },
            "advertising_copy": {
                "headline": f"Discover {name} Today",
                "body": (
                    f"Explore {name}. {benefit} "
                    f"Find out whether it is right for you."
                ),
                "call_to_action": "Learn More"
            },
            "price_reference": {
                "amount": round(price, 2),
                "currency": currency
            },
            "approval_required": True,
            "published": False,
            "advertising_spend_authorized": False,
            "notes": [
                "Marketing content is an initial draft.",
                "Product claims must be checked against evidence.",
                "No discounts or guarantees have been invented.",
                "Owner approval is required before publication."
            ]
        }

        return AgentResult(
            task_id=task_id,
            agent_name="marketing",
            status="completed",
            summary=f"Marketing campaign draft created for {name}.",
            data=campaign,
            requires_approval=True,
            approval_reason=(
                "Owner approval is required before publishing marketing content."
            )
        )


if __name__ == "__main__":

    agent = MarketingAgent()

    sample_product = {
        "name": "Example Travel Organiser",
        "description": (
            "A sample travel organiser designed to keep travel "
            "essentials organised."
        ),
        "target_audience": "Frequent travellers",
        "main_benefit": (
            "Helps keep travel essentials organised in one place."
        ),
        "selling_price": 21.58,
        "currency": "USD"
    }

    result = agent.create_campaign(
        sample_product,
        task_id="marketing-test-001"
    )

    print("MARKETING AGENT REPORT")
    print("Status:", result.status)
    print("Summary:", result.summary)
    print("CAMPAIGN:", result.data)
    print("REQUIRES APPROVAL:", result.requires_approval)
