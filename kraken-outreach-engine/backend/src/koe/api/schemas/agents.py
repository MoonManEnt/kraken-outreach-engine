from pydantic import BaseModel
from typing import Optional


class TriggerProspectingRequest(BaseModel):
    icp_id: str
    max_results: int = 50


class TriggerEnrichmentRequest(BaseModel):
    limit: int = 20


class TriggerOutreachRequest(BaseModel):
    limit: int = 20


class AgentRunResponse(BaseModel):
    task_id: str
    status: str
    message: str
