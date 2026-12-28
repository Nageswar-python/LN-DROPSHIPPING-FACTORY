from datetime import datetime, timezone

from agents.registry import DEPARTMENTS
from backend.agent_contracts import AgentTask, AgentResult, create_task


class CEOOrchestrator:

    def __init__(self):
        self.departments = DEPARTMENTS
        self.tasks: dict[str, AgentTask] = {}
        self.results: dict[str, AgentResult] = {}

    def list_departments(self):
        return self.departments

    def assign_task(
        self,
        department: str,
        instruction: str,
        input_data: dict | None = None
    ) -> AgentTask:

        if department not in self.departments:
            raise ValueError(f"Unknown department: {department}")

        if not instruction.strip():
            raise ValueError("Task instruction cannot be empty")

        task = create_task(
            assigned_to=department,
            instruction=instruction,
            input_data=input_data
        )

        self.tasks[task.task_id] = task
        return task

    def record_result(self, result: AgentResult):

        task = self.tasks.get(result.task_id)

        if task is None:
            raise ValueError("Task not found")

        if result.agent_name != task.assigned_to:
            raise ValueError("Result submitted by the wrong department")

        if result.status not in {
            "completed", "failed", "blocked"
        }:
            raise ValueError("Invalid result status")

        self.results[result.task_id] = result
        return result

    def get_approval_queue(self):

        return [
            result
            for result in self.results.values()
            if result.requires_approval
        ]

    def dashboard(self):

        completed = sum(
            1 for result in self.results.values()
            if result.status == "completed"
        )

        failed = sum(
            1 for result in self.results.values()
            if result.status == "failed"
        )

        blocked = sum(
            1 for result in self.results.values()
            if result.status == "blocked"
        )

        return {
            "business": "LN Web Solutions",
            "department_count": len(self.departments),
            "total_tasks": len(self.tasks),
            "completed_tasks": completed,
            "failed_tasks": failed,
            "blocked_tasks": blocked,
            "pending_tasks": len(self.tasks) - len(self.results),
            "approval_requests": len(self.get_approval_queue()),
            "generated_at": datetime.now(timezone.utc).isoformat()
        }


if __name__ == "__main__":

    ceo = CEOOrchestrator()

    task = ceo.assign_task(
        department="product_research",
        instruction="Research promising products for our first market"
    )

    print("AI CEO started successfully")
    print("Departments:", len(ceo.list_departments()))
    print("Example task:", task)
    print("Dashboard:", ceo.dashboard())
