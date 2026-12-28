
from uuid import uuid4

from backend.agent_runner import AgentRunner


class WorkflowEngine:

    def __init__(self, runner=None):
        self.runner = runner or AgentRunner()
        self.workflows = {}

    def run_workflow(self, workflow_name, steps):

        # Validate workflow name
        if not isinstance(workflow_name, str) or not workflow_name.strip():
            raise ValueError("Workflow name cannot be empty")

        # Validate workflow steps
        if not isinstance(steps, list) or not steps:
            raise ValueError("Workflow must contain at least one step")

        # Validate each step
        for index, step in enumerate(steps):

            if not isinstance(step, dict):
                raise ValueError(
                    f"Step {index + 1} must be a dictionary"
                )

            department = step.get("department")
            instruction = step.get("instruction")
            input_data = step.get("input_data", {})

            if (
                not isinstance(department, str)
                or department not in self.runner.agents
            ):
                raise ValueError(
                    f"Step {index + 1} has an unknown department"
                )

            if not isinstance(instruction, str) or not instruction.strip():
                raise ValueError(
                    f"Step {index + 1} requires a valid instruction"
                )

            if not isinstance(input_data, dict):
                raise ValueError(
                    f"Step {index + 1} input_data must be a dictionary"
                )

        # Create workflow
        workflow_id = str(uuid4())

        workflow = {
            "workflow_id": workflow_id,
            "workflow_name": workflow_name,
            "steps": steps,
            "next_step": 0,
            "status": "running",
            "results": [],
            "approval_history": [],
            "pending_approval": None
        }

        self.workflows[workflow_id] = workflow

        # Execute workflow
        self._execute_remaining(workflow)

        return self._report(workflow)

    def _execute_remaining(self, workflow):

        while workflow["next_step"] < len(workflow["steps"]):

            index = workflow["next_step"]
            step = workflow["steps"][index]

            result = self.runner.run_task(
                department=step["department"],
                instruction=step["instruction"],
                input_data=step.get("input_data", {})
            )

            # Store execution result
            workflow["results"].append({
                "step": index + 1,
                "department": step["department"],
                "status": result.status,
                "summary": result.summary,
                "requires_approval": result.requires_approval,
                "approval_reason": result.approval_reason,
                "task_id": result.task_id
            })

            workflow["next_step"] = index + 1

            # Stop if task is not completed
            if result.status != "completed":
                workflow["status"] = result.status
                return

            # Check approval requirement
            if result.requires_approval:
                workflow["status"] = "awaiting_approval"

                workflow["pending_approval"] = {
                    "step": index + 1,
                    "task_id": result.task_id,
                    "department": step["department"],
                    "reason": result.approval_reason
                }

                return

        # All steps completed
        workflow["status"] = "completed"
        workflow["pending_approval"] = None

    def approve_workflow(self, workflow_id, approved_by):

        workflow = self._get_workflow(workflow_id)

        if workflow["status"] != "awaiting_approval":
            raise ValueError("Workflow is not awaiting approval")

        if not isinstance(approved_by, str) or not approved_by.strip():
            raise ValueError("Approver identity is required")

        pending = workflow["pending_approval"]

        workflow["approval_history"].append({
            "task_id": pending["task_id"],
            "step": pending["step"],
            "decision": "approved",
            "approved_by": approved_by
        })

        workflow["pending_approval"] = None
        workflow["status"] = "running"

        # Resume workflow after approval
        self._execute_remaining(workflow)

        return self._report(workflow)

    def reject_workflow(self, workflow_id, rejected_by, reason):

        workflow = self._get_workflow(workflow_id)

        if workflow["status"] != "awaiting_approval":
            raise ValueError("Workflow is not awaiting approval")

        if not isinstance(rejected_by, str) or not rejected_by.strip():
            raise ValueError("Rejector identity is required")

        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("Rejection reason is required")

        pending = workflow["pending_approval"]

        workflow["approval_history"].append({
            "task_id": pending["task_id"],
            "step": pending["step"],
            "decision": "rejected",
            "rejected_by": rejected_by,
            "reason": reason
        })

        workflow["pending_approval"] = None
        workflow["status"] = "rejected"

        return self._report(workflow)

    def _get_workflow(self, workflow_id):

        workflow = self.workflows.get(workflow_id)

        if workflow is None:
            raise ValueError("Workflow not found")

        return workflow

    def _report(self, workflow):

        return {
            "workflow_id": workflow["workflow_id"],
            "workflow_name": workflow["workflow_name"],
            "status": workflow["status"],
            "total_steps": len(workflow["steps"]),
            "executed_steps": len(workflow["results"]),
            "results": list(workflow["results"]),
            "pending_approval": workflow["pending_approval"],
            "approval_history": list(workflow["approval_history"])
        }


if __name__ == "__main__":

    engine = WorkflowEngine()

    sample_steps = [
        {
            "department": "product_research",
            "instruction": "Evaluate an example product",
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
        },
        {
            "department": "supplier_intelligence",
            "instruction": "Evaluate an example supplier",
            "input_data": {
                "name": "Example Supplier",
                "product_cost_score": 8,
                "shipping_score": 8,
                "delivery_speed_score": 7,
                "reliability_score": 9,
                "return_policy_score": 8,
                "destination_coverage_score": 8,
                "compliance_docs_score": 8,
                "product_cost_amount": 8,
                "shipping_cost_amount": 3,
                "destination": "US",
                "evidence_verified": True
            }
        }
    ]

    report = engine.run_workflow(
        workflow_name="Example Product Evaluation",
        steps=sample_steps
    )

    print("LN DROPSHIPPING WORKFLOW ENGINE")
    print(report)
