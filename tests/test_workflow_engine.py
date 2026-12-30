import unittest
from backend.agent_contracts import AgentResult
from backend.workflow_engine import WorkflowEngine


def sample_steps():
    return [
        {
            "department": "product_research",
            "instruction": "Evaluate an illustrative product",
            "input_data": {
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
        }
    ]


class WorkflowApprovalTests(unittest.TestCase):

    def test_approval_completes_workflow(self):

        engine = WorkflowEngine()

        report = engine.run_workflow(
            "Approval Test",
            sample_steps()
        )

        self.assertEqual(report["status"], "awaiting_approval")

        approved_report = engine.approve_workflow(
            report["workflow_id"],
            "test_owner"
        )

        self.assertEqual(approved_report["status"], "completed")
        self.assertEqual(
            approved_report["approval_history"][0]["decision"],
            "approved"
        )

        print("PASS: Approval resumes workflow successfully.")

    def test_rejection_stops_workflow(self):

        engine = WorkflowEngine()

        report = engine.run_workflow(
            "Rejection Test",
            sample_steps()
        )

        rejected_report = engine.reject_workflow(
            report["workflow_id"],
            "test_owner",
            "Product requires further research."
        )

        self.assertEqual(rejected_report["status"], "rejected")
        self.assertEqual(
            rejected_report["approval_history"][0]["decision"],
            "rejected"
        )

        print("PASS: Rejection stops workflow successfully.")

    def test_duplicate_approval_is_blocked(self):

        engine = WorkflowEngine()

        report = engine.run_workflow(
            "Duplicate Approval Test",
            sample_steps()
        )

        engine.approve_workflow(
            report["workflow_id"],
            "test_owner"
        )

        with self.assertRaises(ValueError):
            engine.approve_workflow(
                report["workflow_id"],
                "test_owner"
            )

        print("PASS: Duplicate approval is blocked.")

class WorkflowFailureTests(unittest.TestCase):

    def test_failed_agent_is_saved_and_persisted(self):

        class FailingRunner:

            agents = {
                "product_research": object()
            }

            def __init__(self):
                self.call_count = 0

            def run_task(self, department, instruction, input_data=None):
                self.call_count += 1

                return AgentResult(
                    task_id="test-failed-task",
                    agent_name=department,
                    status="failed",
                    summary="Simulated agent failure.",
                    data={"error": "Simulated test error."}
                )

        runner = FailingRunner()
        engine = WorkflowEngine(runner=runner)

        report = engine.run_workflow(
            "Agent Failure Test",
            sample_steps()
        )

        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["executed_steps"], 1)
        self.assertEqual(runner.call_count, 1)

        workflow_id = report["workflow_id"]

        # Load the workflow using a new engine instance.
        new_engine = WorkflowEngine(runner=runner)
        saved_report = new_engine.get_workflow(workflow_id)

        self.assertEqual(saved_report["status"], "failed")
        self.assertEqual(saved_report["executed_steps"], 1)
        self.assertEqual(
            saved_report["results"][0]["status"],
            "failed"
        )

        print("PASS: Failed agent result is saved and persisted.")

class WorkflowExceptionTests(unittest.TestCase):

    def test_unexpected_exception_is_saved_and_persisted(self):

        class CrashingRunner:

            agents = {
                "product_research": object()
            }

            def run_task(self, department, instruction, input_data=None):
                raise RuntimeError("Simulated unexpected error.")

        engine = WorkflowEngine(runner=CrashingRunner())

        report = engine.run_workflow(
            "Unexpected Exception Test",
            sample_steps()
        )

        self.assertEqual(report["status"], "failed")
        self.assertEqual(report["executed_steps"], 1)

        result = report["results"][0]

        self.assertEqual(result["status"], "failed")
        self.assertEqual(
            result["error"],
            "Simulated unexpected error."
        )

        self.assertIsNone(result["task_id"])

        new_engine = WorkflowEngine(runner=CrashingRunner())

        saved_report = new_engine.get_workflow(
            report["workflow_id"]
        )

        self.assertEqual(saved_report["status"], "failed")
        self.assertEqual(
            saved_report["results"][0]["error"],
            "Simulated unexpected error."
        )

        print("PASS: Unexpected execution exception is saved and persisted.")

if __name__ == "__main__":
    unittest.main(verbosity=2)
