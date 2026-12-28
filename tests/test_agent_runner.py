from backend.agent_runner import AgentRunner

runner = AgentRunner()

tests = [
    (
        "supplier_intelligence",
        "Evaluate sample supplier",
        {
            "product_cost_score": 8,
            "shipping_cost_score": 8,
            "delivery_speed_score": 7,
            "reliability_score": 9,
            "return_policy_score": 8,
            "destination_coverage_score": 8,
            "compliance_documentation_score": 8,
            "product_cost_amount": 8,
            "shipping_cost_amount": 3,
            "currency": "USD",
            "destination_country": "United States",
            "evidence": {"verified": True}
        }
    ),
    (
        "finance_pricing",
        "Calculate sample product price",
        {
            "product_cost": 8,
            "shipping_cost": 3,
            "other_variable_costs": 1,
            "payment_fee_rate": 0.03,
            "payment_fixed_fee": 0.30,
            "target_margin": 0.40,
            "currency": "USD"
        }
    ),
    (
        "store_management",
        "Create sample product listing",
        {
            "name": "Example Travel Organiser",
            "description": "An illustrative travel organiser.",
            "category": "Travel Accessories",
            "selling_price": 21.58,
            "currency": "USD"
        }
    ),
    (
        "marketing",
        "Create sample product campaign",
        {
            "name": "Example Travel Organiser",
            "description": "An illustrative travel organiser.",
            "target_audience": "Frequent travellers",
            "main_benefit": "Keeps travel essentials organised",
            "currency": "USD",
            "selling_price": 21.58
        }
    ),
    (
        "operations",
        "Create sample order",
        {
            "action": "create_order",
            "order": {
                "order_id": "TEST-ORDER-001",
                "product_name": "Example Travel Organiser",
                "quantity": 1,
                "customer_country": "United States",
                "supplier_name": "Example Supplier"
            }
        }
    ),
    (
        "customer_support",
        "Handle sample customer enquiry",
        {
            "customer_reference": "TEST-CUSTOMER-001",
            "message": "What material is this product made from?"
        }
    )
]

print("\nLN WEB SOLUTIONS - INTEGRATION TEST")
print("=" * 45)

for department, instruction, data in tests:

    result = runner.run_task(
        department,
        instruction,
        data
    )

    print("\nDEPARTMENT:", department)
    print("STATUS:", result.status)
    print("AGENT:", result.agent_name)
    print("SUMMARY:", result.summary)

    assert result.agent_name == department
    assert result.status == "completed", (
        f"{department} failed: {result.data}"
    )

print("\n" + "=" * 45)
print("ALL SIX ADDITIONAL AGENT TESTS PASSED")

print("\nFINAL CEO DASHBOARD:")
print(runner.ceo.dashboard())

print("\nAPPROVAL QUEUE SIZE:")
print(len(runner.ceo.get_approval_queue()))
