import unittest
from backend.agent_contracts import AgentResult
from backend.workflow_engine import WorkflowEngine
import sqlite3
from backend.database import get_connection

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

class WorkflowTransactionTests(unittest.TestCase):

    def test_update_failure_rolls_back_step_insert(self):

        engine = WorkflowEngine()

        report = engine.run_workflow(
            "Transaction Rollback Test",
            sample_steps()
        )

        workflow_id = report["workflow_id"]
        trigger_name = "test_force_workflow_update_failure"

        with get_connection() as connection:
            original_next_step = connection.execute(
                """
                SELECT next_step
                FROM workflow_runs
                WHERE workflow_id = ?
                """,
                (workflow_id,)
            ).fetchone()["next_step"]

            original_step_count = connection.execute(
                """
                SELECT COUNT(*) AS total
                FROM workflow_steps
                WHERE workflow_id = ?
                """,
                (workflow_id,)
            ).fetchone()["total"]

            connection.execute(f"""
                CREATE TRIGGER {trigger_name}
                BEFORE UPDATE ON workflow_runs
                WHEN OLD.workflow_id = '{workflow_id}'
                BEGIN
                    SELECT RAISE(ABORT, 'Simulated update failure');
                END;
            """)

        workflow = {
            "workflow_id": workflow_id,
            "status": "failed",
            "next_step": original_next_step + 1,
            "pending_approval": None
        }

        new_result = {
            "step": 2,
            "department": "product_research",
            "status": "failed",
            "summary": "Rollback test",
            "task_id": "rollback-test-task"
        }

        try:
            with self.assertRaises(sqlite3.IntegrityError):
                engine._save_step_and_workflow(
                    workflow,
                    new_result
                )

        finally:
            with get_connection() as connection:
                connection.execute(
                    f"DROP TRIGGER IF EXISTS {trigger_name}"
                )

        with get_connection() as connection:

            saved_next_step = connection.execute(
                """
                SELECT next_step
                FROM workflow_runs
                WHERE workflow_id = ?
                """,
                (workflow_id,)
            ).fetchone()["next_step"]

            saved_step_count = connection.execute(
                """
                SELECT COUNT(*) AS total
                FROM workflow_steps
                WHERE workflow_id = ?
                """,
                (workflow_id,)
            ).fetchone()["total"]

        self.assertEqual(saved_next_step, original_next_step)
        self.assertEqual(saved_step_count, original_step_count)

        print("PASS: Failed workflow update rolls back step insertion.")
if __name__ == "__main__":
    unittest.main(verbosity=2)
