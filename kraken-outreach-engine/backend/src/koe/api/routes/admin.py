from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from koe.api.schemas.agents import (
    TriggerProspectingRequest,
    TriggerEnrichmentRequest,
    TriggerOutreachRequest,
    AgentRunResponse,
)
from koe.db.session import get_session
from koe.db.models import ICPDefinition
from koe.orchestration.tasks import (
    trigger_prospecting_for_icp,
    run_enrichment_batch,
    run_outreach_batch,
)

router = APIRouter(prefix="/admin", tags=["admin"])


@router.post("/trigger/prospecting", response_model=AgentRunResponse)
async def trigger_prospecting(req: TriggerProspectingRequest):
    task = trigger_prospecting_for_icp.delay(req.icp_id, req.max_results)
    return AgentRunResponse(task_id=task.id, status="queued", message="Prospecting run queued")


@router.post("/trigger/enrichment", response_model=AgentRunResponse)
async def trigger_enrichment(req: TriggerEnrichmentRequest):
    task = run_enrichment_batch.delay(req.limit)
    return AgentRunResponse(task_id=task.id, status="queued", message="Enrichment run queued")


@router.post("/trigger/outreach", response_model=AgentRunResponse)
async def trigger_outreach(req: TriggerOutreachRequest):
    task = run_outreach_batch.delay(req.limit)
    return AgentRunResponse(task_id=task.id, status="queued", message="Outreach run queued")


@router.get("/icps")
async def list_icps(session: AsyncSession = Depends(get_session)):
    rows = (
        await session.execute(
            select(ICPDefinition).where(ICPDefinition.active.is_(True))
        )
    ).scalars().all()
    return [
        {
            "id": r.id,
            "name": r.name,
            "industry_filters": r.industry_filters,
            "revenue_band_filters": r.revenue_band_filters,
            "geography_filters": r.geography_filters,
            "role_title_filters": r.role_title_filters,
            "active": r.active,
        }
        for r in rows
    ]
