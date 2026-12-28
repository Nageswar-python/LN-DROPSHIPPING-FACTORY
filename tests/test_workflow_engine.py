import unittest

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


if __name__ == "__main__":
    unittest.main(verbosity=2)
