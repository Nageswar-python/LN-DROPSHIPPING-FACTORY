import os
import secrets
from typing import Any
from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException, Header, Depends
from pydantic import BaseModel, Field, field_validator

from backend.database import get_connection
from backend.workflow_engine import WorkflowEngine

load_dotenv()

def verify_api_key(
    x_api_key: str | None = Header(default=None)
):
    expected_key = os.getenv("FACTORY_API_KEY")

    if not expected_key:
        raise HTTPException(
            status_code=503,
            detail="API security is not configured"
        )

    if not x_api_key or not secrets.compare_digest(
        x_api_key,
        expected_key
    ):
        raise HTTPException(
            status_code=401,
            detail="Invalid or missing API key"
        )

app = FastAPI(
    title="LN Web Solutions Dropshipping Factory",
    version="0.2.0"
)

# One shared engine instance for this API process.
workflow_engine = WorkflowEngine()


# -------------------------
# Request models
# -------------------------

class WorkflowStepRequest(BaseModel):
    department: str = Field(min_length=1)
    instruction: str = Field(min_length=1)
    input_data: dict[str, Any] = Field(default_factory=dict)

    @field_validator("department", "instruction", mode="before")
    @classmethod
    def strip_required_text(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value


class WorkflowRequest(BaseModel):
    workflow_name: str = Field(min_length=1)
    steps: list[WorkflowStepRequest] = Field(min_length=1)

    @field_validator("workflow_name", mode="before")
    @classmethod
    def strip_workflow_name(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value


class ApprovalRequest(BaseModel):
    approved_by: str = Field(min_length=1)

    @field_validator("approved_by", mode="before")
    @classmethod
    def strip_approver(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value


class RejectionRequest(BaseModel):
    rejected_by: str = Field(min_length=1)
    reason: str = Field(min_length=1)

    @field_validator("rejected_by", "reason", mode="before")
    @classmethod
    def strip_rejection_text(cls, value):
        if isinstance(value, str):
            return value.strip()
        return value


# -------------------------
# Existing endpoints
# -------------------------

@app.get("/")
def home():
    return {
        "business": "LN Web Solutions",
        "message": "Dropshipping Factory is running!"
    }


@app.get("/health")
def health():
    return {
        "status": "healthy",
        "version": "0.2.0"
    }


# -------------------------
# Workflow endpoints
# -------------------------

@app.post("/workflows")
def start_workflow(
    request: WorkflowRequest,
    _: None = Depends(verify_api_key)
):

    try:
        steps = [
            step.model_dump()
            for step in request.steps
        ]

        return workflow_engine.run_workflow(
            workflow_name=request.workflow_name,
            steps=steps
        )

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        )


@app.get("/workflows")
def list_workflows(
    _: None = Depends(verify_api_key)
):

    with get_connection() as connection:
        rows = connection.execute("""
            SELECT
                workflow_id,
                workflow_name,
                status,
                total_steps,
                next_step,
                created_at,
                updated_at
            FROM workflow_runs
            ORDER BY created_at DESC
        """).fetchall()

    return {
        "total": len(rows),
        "workflows": [dict(row) for row in rows]
    }


@app.get("/workflows/{workflow_id}")
def get_workflow(
    workflow_id: str,
    _: None = Depends(verify_api_key)
):

    try:
        return workflow_engine.get_workflow(workflow_id)

    except ValueError as error:
        raise HTTPException(
            status_code=404,
            detail=str(error)
        )


@app.post("/workflows/{workflow_id}/approve")
def approve_workflow(
    workflow_id: str,
    request: ApprovalRequest,
    _: None = Depends(verify_api_key)
):

    try:
        return workflow_engine.approve_workflow(
            workflow_id=workflow_id,
            approved_by=request.approved_by
        )

    except ValueError as error:
        message = str(error)
        status_code = 404 if message == "Workflow not found" else 400

        raise HTTPException(
            status_code=status_code,
            detail=message
        )

@app.post("/workflows/{workflow_id}/reject")
def reject_workflow(
    workflow_id: str,
    request: RejectionRequest,
    _: None = Depends(verify_api_key)
):

    try:
        return workflow_engine.reject_workflow(
            workflow_id=workflow_id,
            rejected_by=request.rejected_by,
            reason=request.reason
        )

    except ValueError as error:
        message = str(error)
        status_code = 404 if message == "Workflow not found" else 400

        raise HTTPException(
            status_code=status_code,
            detail=message
        )
