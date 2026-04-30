from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from koe.db.session import get_session
from koe.db.models import Prospect
from koe.api.schemas.prospects import ProspectOut

router = APIRouter(prefix="/prospects", tags=["prospects"])


@router.get("", response_model=list[ProspectOut])
async def list_prospects(
    stage: str | None = None,
    session: AsyncSession = Depends(get_session),
):
    q = select(Prospect)
    if stage:
        q = q.where(Prospect.pipeline_stage == stage)
    rows = (await session.execute(q.order_by(Prospect.created_at.desc()))).scalars().all()
    return rows


@router.get("/{prospect_id}", response_model=ProspectOut)
async def get_prospect(prospect_id: str, session: AsyncSession = Depends(get_session)):
    p = await session.get(Prospect, prospect_id)
    if not p:
        raise HTTPException(status_code=404, detail="Not found")
    return p
