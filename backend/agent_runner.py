from backend.ceo import CEOOrchestrator
from backend.agent_contracts import AgentResult

from agents.product_research import ProductResearchAgent
from agents.supplier_intelligence import SupplierIntelligenceAgent
from agents.finance_pricing import FinancePricingAgent
from agents.store_management import StoreManagementAgent
from agents.marketing import MarketingAgent
from agents.operations import OperationsAgent
from agents.customer_support import CustomerSupportAgent


class AgentRunner:

    def __init__(self, ceo=None):

        self.ceo = ceo or CEOOrchestrator()

        self.agents = {
            "product_research": ProductResearchAgent(),
            "supplier_intelligence": SupplierIntelligenceAgent(),
            "finance_pricing": FinancePricingAgent(),
            "store_management": StoreManagementAgent(),
            "marketing": MarketingAgent(),
            "operations": OperationsAgent(),
            "customer_support": CustomerSupportAgent(),
        }

    def run_task(
        self,
        department: str,
        instruction: str,
        input_data: dict | None = None
    ) -> AgentResult:

        if department not in self.agents:
            raise ValueError(
                f"Unknown department: {department}"
            )

        if not isinstance(input_data, (dict, type(None))):
            raise ValueError("input_data must be a dictionary")

        task = self.ceo.assign_task(
            department=department,
            instruction=instruction,
            input_data=input_data
        )

        data = task.input_data
        agent = self.agents[department]

        try:

            if department == "product_research":
                result = agent.evaluate_product(data, task.task_id)

            elif department == "supplier_intelligence":
                result = agent.evaluate_supplier(data, task.task_id)

            elif department == "finance_pricing":
                result = agent.calculate_price(data, task.task_id)

            elif department == "store_management":
                result = agent.create_product_draft(data, task.task_id)

            elif department == "marketing":
                result = agent.create_campaign(data, task.task_id)

            elif department == "customer_support":
                result = agent.handle_message(data, task.task_id)

            elif department == "operations":

                action = data.get("action", "create_order")

                if action == "create_order":
                    result = agent.create_order(
                        data.get("order", {}),
                        task.task_id
                    )

                elif action == "update_order_status":
                    result = agent.update_order_status(
                        data.get("order", {}),
                        data.get("new_status", ""),
                        task.task_id
                    )

                else:
                    result = AgentResult(
                        task_id=task.task_id,
                        agent_name=department,
                        status="blocked",
                        summary="Unknown operations action.",
                        data={
                            "supported_actions": [
                                "create_order",
                                "update_order_status"
                            ]
                        }
                    )

            self.ceo.record_result(result)
            return result

        except Exception as error:

            result = AgentResult(
                task_id=task.task_id,
                agent_name=department,
                status="failed",
                summary="Agent execution failed.",
                data={"error": str(error)}
            )

            self.ceo.record_result(result)
            return result


if __name__ == "__main__":

    runner = AgentRunner()

    print("LN WEB SOLUTIONS AGENT RUNNER")
    print("Registered departments:", len(runner.agents))

    for department in runner.agents:
        print("-", department)

    print("Agent runner initialized successfully.")
