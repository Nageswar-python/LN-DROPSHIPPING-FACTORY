import json
from datetime import datetime, timezone
from uuid import uuid4

from backend.agent_runner import AgentRunner
from backend.database import get_connection


def current_time():
    return datetime.now(timezone.utc).isoformat()


class WorkflowEngine:

    def __init__(self, runner=None):
        self.runner = runner or AgentRunner()
        self.workflows = {}

    def run_workflow(self, workflow_name, steps):

        if not isinstance(workflow_name, str) or not workflow_name.strip():
            raise ValueError("Workflow name cannot be empty")

        if not isinstance(steps, list) or not steps:
            raise ValueError("Workflow must contain at least one step")

        for index, step in enumerate(steps):

            if not isinstance(step, dict):
                raise ValueError(f"Step {index + 1} must be a dictionary")

            department = step.get("department")
            instruction = step.get("instruction")
            input_data = step.get("input_data", {})

            if not isinstance(department, str) or department not in self.runner.agents:
                raise ValueError(f"Step {index + 1} has an unknown department")

            if not isinstance(instruction, str) or not instruction.strip():
                raise ValueError(f"Step {index + 1} requires a valid instruction")

            if not isinstance(input_data, dict):
                raise ValueError(f"Step {index + 1} input_data must be a dictionary")

        now = current_time()
        workflow_id = str(uuid4())

        workflow = {
            "workflow_id": workflow_id,
            "workflow_name": workflow_name,
            "steps": steps,
            "next_step": 0,
            "status": "running",
            "results": [],
            "approval_history": [],
            "pending_approval": None,
            "created_at": now,
            "updated_at": now
        }

        self.workflows[workflow_id] = workflow
        self._save_workflow(workflow)
        self._execute_remaining(workflow)

        return self._report(workflow)

    def _save_workflow(self, workflow):

        workflow["updated_at"] = current_time()

        with get_connection() as connection:
            connection.execute("""
                INSERT INTO workflow_runs (
                    workflow_id, workflow_name, status,
                    total_steps, next_step, steps_json,
                    pending_approval_json, created_at, updated_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(workflow_id) DO UPDATE SET
                    status = excluded.status,
                    next_step = excluded.next_step,
                    pending_approval_json = excluded.pending_approval_json,
                    updated_at = excluded.updated_at
            """, (
                workflow["workflow_id"],
                workflow["workflow_name"],
                workflow["status"],
                len(workflow["steps"]),
                workflow["next_step"],
                json.dumps(workflow["steps"]),
                json.dumps(workflow["pending_approval"])
                if workflow["pending_approval"] is not None else None,
                workflow["created_at"],
                workflow["updated_at"]
            ))

    def _save_step_and_workflow(self, workflow, result):

        workflow["updated_at"] = current_time()

        with get_connection() as connection:

            connection.execute("""
                INSERT INTO workflow_steps (
                    workflow_id, step_number, department,
                    status, task_id, result_json, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                workflow["workflow_id"],
                result["step"],
                result["department"],
                result["status"],
                result["task_id"],
                json.dumps(result),
                current_time()
            ))

            connection.execute("""
                UPDATE workflow_runs
                SET status = ?,
                    next_step = ?,
                    pending_approval_json = ?,
                    updated_at = ?
                WHERE workflow_id = ?
            """, (
                workflow["status"],
                workflow["next_step"],
                json.dumps(workflow["pending_approval"])
                if workflow["pending_approval"] is not None else None,
                workflow["updated_at"],
                workflow["workflow_id"]
            ))

    def _save_approval(self, workflow_id, decision):

        with get_connection() as connection:
            connection.execute("""
                INSERT INTO workflow_approvals (
                    workflow_id, task_id, step_number,
                    decision, actor, reason, created_at
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, (
                workflow_id,
                decision["task_id"],
                decision["step"],
                decision["decision"],
                decision.get("approved_by") or decision.get("rejected_by"),
                decision.get("reason"),
                current_time()
            ))

    def _execute_remaining(self, workflow):

        while workflow["next_step"] < len(workflow["steps"]):

            index = workflow["next_step"]
            step = workflow["steps"][index]

            try:
                result = self.runner.run_task(
                    department=step["department"],
                    instruction=step["instruction"],
                    input_data=step.get("input_data", {})
                )

            except Exception as error:

                step_result = {
                    "step": index + 1,
                    "department": step["department"],
                    "status": "failed",
                    "summary": "Unexpected workflow execution error.",
                    "requires_approval": False,
                    "approval_reason": None,
                    "task_id": None,
                    "error": str(error)
                }

                workflow["results"].append(step_result)
                workflow["next_step"] = index + 1
                workflow["status"] = "failed"
                workflow["pending_approval"] = None

                self._save_step_and_workflow(workflow, step_result)
                return

            step_result = {
                "step": index + 1,
                "department": step["department"],
                "status": result.status,
                "summary": result.summary,
                "requires_approval": result.requires_approval,
                "approval_reason": result.approval_reason,
                "task_id": result.task_id
            }

            workflow["results"].append(step_result)
            workflow["next_step"] = index + 1

            if result.status != "completed":
                workflow["status"] = result.status
                workflow["pending_approval"] = None

            elif result.requires_approval:
                workflow["status"] = "awaiting_approval"
                workflow["pending_approval"] = {
                    "step": index + 1,
                    "task_id": result.task_id,
                    "department": step["department"],
                    "reason": result.approval_reason
                }

            elif workflow["next_step"] >= len(workflow["steps"]):
                workflow["status"] = "completed"
                workflow["pending_approval"] = None

            else:
                workflow["status"] = "running"
                workflow["pending_approval"] = None

            # The step result and the workflow checkpoint are committed
            # together in one SQLite transaction.
            self._save_step_and_workflow(workflow, step_result)

            if workflow["status"] != "running":
                return

        # Complete the workflow when all steps have finished.
        if (
            workflow["status"] == "running"
            and workflow["next_step"] >= len(workflow["steps"])
        ):
            workflow["status"] = "completed"
            workflow["pending_approval"] = None
            self._save_workflow(workflow)

    def approve_workflow(self, workflow_id, approved_by):

        workflow = self._get_workflow(workflow_id)

        if workflow["status"] != "awaiting_approval":
            raise ValueError("Workflow is not awaiting approval")

        if not isinstance(approved_by, str) or not approved_by.strip():
            raise ValueError("Approver identity is required")

        pending = workflow["pending_approval"]

        decision = {
            "task_id": pending["task_id"],
            "step": pending["step"],
            "decision": "approved",
            "approved_by": approved_by
        }

        self._save_approval(workflow_id, decision)
        workflow["approval_history"].append(decision)
        workflow["pending_approval"] = None
        workflow["status"] = "running"

        self._save_workflow(workflow)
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

        decision = {
            "task_id": pending["task_id"],
            "step": pending["step"],
            "decision": "rejected",
            "rejected_by": rejected_by,
            "reason": reason
        }

        self._save_approval(workflow_id, decision)
        workflow["approval_history"].append(decision)
        workflow["pending_approval"] = None
        workflow["status"] = "rejected"

        self._save_workflow(workflow)

        return self._report(workflow)

    def _get_workflow(self, workflow_id):

        workflow = self.workflows.get(workflow_id)

        if workflow is not None:
            return workflow

        with get_connection() as connection:

            row = connection.execute("""
                SELECT * FROM workflow_runs WHERE workflow_id = ?
            """, (workflow_id,)).fetchone()

            if row is None:
                raise ValueError("Workflow not found")

            step_rows = connection.execute("""
                SELECT result_json FROM workflow_steps
                WHERE workflow_id = ?
                ORDER BY step_number
            """, (workflow_id,)).fetchall()

            approval_rows = connection.execute("""
                SELECT task_id, step_number, decision, actor, reason
                FROM workflow_approvals
                WHERE workflow_id = ?
                ORDER BY id
            """, (workflow_id,)).fetchall()

        results = [json.loads(item["result_json"]) for item in step_rows]

        approval_history = []

        for item in approval_rows:
            decision = {
                "task_id": item["task_id"],
                "step": item["step_number"],
                "decision": item["decision"]
            }

            if item["decision"] == "approved":
                decision["approved_by"] = item["actor"]
            else:
                decision["rejected_by"] = item["actor"]
                decision["reason"] = item["reason"]

            approval_history.append(decision)

        workflow = {
            "workflow_id": row["workflow_id"],
            "workflow_name": row["workflow_name"],
            "status": row["status"],
            "steps": json.loads(row["steps_json"]),
            "next_step": row["next_step"],
            "results": results,
            "pending_approval": (
                json.loads(row["pending_approval_json"])
                if row["pending_approval_json"] else None
            ),
            "approval_history": approval_history,
            "created_at": row["created_at"],
            "updated_at": row["updated_at"]
        }

        self.workflows[workflow_id] = workflow
        return workflow

    def get_workflow(self, workflow_id):

        workflow = self._get_workflow(workflow_id)

        return self._report(workflow)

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

    report = engine.run_workflow(
        "Day 13 Database Persistence Test",
        sample_steps
    )

    print("LN DROPSHIPPING PERSISTENT WORKFLOW")
    print(report)
