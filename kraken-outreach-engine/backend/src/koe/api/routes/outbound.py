from datetime import datetime, UTC
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from koe.db.session import get_session
from koe.db.models import OutboundMessage, Prospect
from koe.api.schemas.outbound import OutboundMessageOut, EditMessageRequest, RejectRequest

router = APIRouter(prefix="/outbound", tags=["outbound"])


def _to_out(msg: OutboundMessage, prospect: Prospect | None) -> OutboundMessageOut:
    return OutboundMessageOut(
        id=msg.id,
        prospect_id=msg.prospect_id,
        prospect_company_name=prospect.company_name if prospect else "Unknown",
        prospect_contact_name=prospect.contact_name if prospect else "Unknown",
        prospect_contact_email=prospect.contact_email if prospect else None,
        channel=msg.channel,
        subject=msg.subject,
        body=msg.body,
        status=msg.status,
        sequence_step=msg.sequence_step,
        scheduled_for=msg.scheduled_for,
        created_at=msg.created_at,
    )


@router.get("", response_model=list[OutboundMessageOut])
async def list_outbound(
    status: str | None = "pending_approval",
    session: AsyncSession = Depends(get_session),
):
    q = select(OutboundMessage).order_by(OutboundMessage.created_at.desc())
    if status:
        q = q.where(OutboundMessage.status == status)
    messages = (await session.execute(q)).scalars().all()
    if not messages:
        return []
    prospect_ids = list({m.prospect_id for m in messages})
    prospects = {
        p.id: p
        for p in (
            await session.execute(select(Prospect).where(Prospect.id.in_(prospect_ids)))
        ).scalars().all()
    }
    return [_to_out(m, prospects.get(m.prospect_id)) for m in messages]


@router.patch("/{message_id}", response_model=OutboundMessageOut)
async def edit_message(
    message_id: str,
    req: EditMessageRequest,
    session: AsyncSession = Depends(get_session),
):
    msg = await session.get(OutboundMessage, message_id)
    if not msg:
        raise HTTPException(status_code=404, detail="Not found")
    if msg.status != "pending_approval":
        raise HTTPException(status_code=409, detail="Can only edit pending_approval messages")
    if req.body is not None:
        msg.body = req.body
        msg.edited_before_send = True
    if req.subject is not None:
        msg.subject = req.subject
    await session.commit()
    await session.refresh(msg)
    prospect = await session.get(Prospect, msg.prospect_id)
    return _to_out(msg, prospect)


@router.post("/{message_id}/approve", response_model=OutboundMessageOut)
async def approve_message(
    message_id: str,
    session: AsyncSession = Depends(get_session),
):
    msg = await session.get(OutboundMessage, message_id)
    if not msg:
        raise HTTPException(status_code=404, detail="Not found")
    if msg.status != "pending_approval":
        raise HTTPException(status_code=409, detail="Message is not pending approval")
    msg.status = "approved"
    msg.approved_at = datetime.now(UTC)
    msg.approved_by = "web"
    await session.commit()
    await session.refresh(msg)
    # Lazy import avoids circular dependency at module load time.
    from koe.orchestration.tasks import send_approved_message
    send_approved_message.delay(message_id)
    prospect = await session.get(Prospect, msg.prospect_id)
    return _to_out(msg, prospect)


@router.post("/{message_id}/reject", response_model=OutboundMessageOut)
async def reject_message(
    message_id: str,
    req: RejectRequest,
    session: AsyncSession = Depends(get_session),
):
    msg = await session.get(OutboundMessage, message_id)
    if not msg:
        raise HTTPException(status_code=404, detail="Not found")
    if msg.status not in ("pending_approval", "approved"):
        raise HTTPException(
            status_code=409, detail="Message cannot be rejected in its current state"
        )
    msg.status = "rejected"
    if req.reason:
        msg.failure_reason = req.reason
    await session.commit()
    await session.refresh(msg)
    prospect = await session.get(Prospect, msg.prospect_id)
    return _to_out(msg, prospect)
