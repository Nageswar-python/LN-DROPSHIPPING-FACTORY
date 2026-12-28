from typing import Any

from backend.agent_contracts import AgentResult


class FinancePricingAgent:

    def calculate_price(
        self,
        product: dict[str, Any],
        task_id: str
    ) -> AgentResult:

        required = [
            "product_cost",
            "shipping_cost",
            "other_variable_costs",
            "payment_fee_rate",
            "payment_fixed_fee",
            "target_margin",
            "currency",
        ]

        missing = [
            field for field in required
            if field not in product or product[field] is None
        ]

        if missing:
            return AgentResult(
                task_id=task_id,
                agent_name="finance_pricing",
                status="blocked",
                summary="Pricing information is incomplete.",
                data={"missing_fields": missing}
            )

        amount_fields = [
            "product_cost",
            "shipping_cost",
            "other_variable_costs",
            "payment_fixed_fee",
        ]

        invalid = []

        for field in amount_fields:
            value = product[field]
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or value < 0
            ):
                invalid.append(field)

        for field in ("payment_fee_rate", "target_margin"):
            value = product[field]
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not 0 <= value < 1
            ):
                invalid.append(field)

        if invalid:
            return AgentResult(
                task_id=task_id,
                agent_name="finance_pricing",
                status="blocked",
                summary="Pricing data contains invalid values.",
                data={"invalid_fields": sorted(set(invalid))}
            )

        currency = product["currency"]

        if not isinstance(currency, str) or not currency.strip():
            return AgentResult(
                task_id=task_id,
                agent_name="finance_pricing",
                status="blocked",
                summary="A valid currency code is required.",
                data={"invalid_fields": ["currency"]}
            )

        payment_rate = product["payment_fee_rate"]
        target_margin = product["target_margin"]

        if payment_rate + target_margin >= 1:
            return AgentResult(
                task_id=task_id,
                agent_name="finance_pricing",
                status="blocked",
                summary=(
                    "Payment fee rate and target margin leave no "
                    "room for a valid selling price."
                ),
                data={
                    "payment_fee_rate": payment_rate,
                    "target_margin": target_margin
                }
            )

        fixed_costs = (
            product["product_cost"]
            + product["shipping_cost"]
            + product["other_variable_costs"]
            + product["payment_fixed_fee"]
        )

        # Payment percentage is charged on the selling price.
        selling_price = fixed_costs / (
            1 - payment_rate - target_margin
        )

        payment_percentage_fee = selling_price * payment_rate
        total_variable_cost = (
            product["product_cost"]
            + product["shipping_cost"]
            + product["other_variable_costs"]
            + product["payment_fixed_fee"]
            + payment_percentage_fee
        )

        contribution_profit = selling_price - total_variable_cost

        actual_margin = (
            contribution_profit / selling_price
            if selling_price > 0 else 0
        )

        report = {
            "product_name": product.get("product_name", "Unnamed product"),
            "currency": currency.upper(),
            "product_cost": round(product["product_cost"], 2),
            "shipping_cost": round(product["shipping_cost"], 2),
            "other_variable_costs": round(
                product["other_variable_costs"], 2
            ),
            "payment_fixed_fee": round(
                product["payment_fixed_fee"], 2
            ),
            "payment_percentage_fee": round(
                payment_percentage_fee, 2
            ),
            "total_variable_cost": round(total_variable_cost, 2),
            "recommended_selling_price": round(selling_price, 2),
            "estimated_contribution_profit": round(
                contribution_profit, 2
            ),
            "target_margin": target_margin,
            "estimated_actual_margin": round(actual_margin, 4),
            "taxes_included": False,
            "excluded_costs": [
                "Unprovided taxes and duties",
                "Advertising costs",
                "Fixed business overhead",
                "Unprovided refund and chargeback costs"
            ],
            "note": (
                "This is an estimate based on supplied inputs. "
                "It is not a verified net-profit calculation."
            )
        }

        return AgentResult(
            task_id=task_id,
            agent_name="finance_pricing",
            status="completed",
            summary=(
                f"Suggested price for {report['product_name']}: "
                f"{report['currency']} "
                f"{report['recommended_selling_price']:.2f}."
            ),
            data=report,
            requires_approval=True,
            approval_reason=(
                "Selling prices require owner review before publication."
            )
        )


if __name__ == "__main__":

    agent = FinancePricingAgent()

    sample_product = {
        "product_name": "Example Travel Organiser",
        "product_cost": 8.00,
        "shipping_cost": 3.00,
        "other_variable_costs": 1.00,
        "payment_fee_rate": 0.03,
        "payment_fixed_fee": 0.30,
        "target_margin": 0.40,
        "currency": "USD"
    }

    result = agent.calculate_price(
        sample_product,
        task_id="pricing-test-001"
    )

    print("FINANCE AND PRICING REPORT")
    print(result.summary)
    print("Status:", result.status)
    print("Report:", result.data)
    print("Requires approval:", result.requires_approval)
