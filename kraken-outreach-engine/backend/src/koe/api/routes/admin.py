from fastapi import APIRouter, HTTPException
from koe.api.schemas.agents import TriggerProspectingRequest, TriggerEnrichmentRequest, AgentRunResponse
from koe.orchestration.tasks import trigger_prospecting_for_icp, run_enrichment_batch

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/trigger/prospecting", response_model=AgentRunResponse)
async def trigger_prospecting(req: TriggerProspectingRequest):
    task = trigger_prospecting_for_icp.delay(req.icp_id, req.max_results)
    return AgentRunResponse(task_id=task.id, status="queued", message="Prospecting run queued")


@router.post("/trigger/enrichment", response_model=AgentRunResponse)
async def trigger_enrichment(req: TriggerEnrichmentRequest):
    task = run_enrichment_batch.delay(req.limit)
    return AgentRunResponse(task_id=task.id, status="queued", message="Enrichment run queued")
