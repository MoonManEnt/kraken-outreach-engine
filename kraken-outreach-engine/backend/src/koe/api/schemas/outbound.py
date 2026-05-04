from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class OutboundMessageOut(BaseModel):
    id: str
    prospect_id: str
    prospect_company_name: str
    prospect_contact_name: str
    prospect_contact_email: Optional[str] = None
    channel: str
    subject: Optional[str] = None
    body: str
    status: str
    sequence_step: Optional[int] = None
    scheduled_for: Optional[datetime] = None
    created_at: datetime


class EditMessageRequest(BaseModel):
    subject: Optional[str] = None
    body: Optional[str] = None


class RejectRequest(BaseModel):
    reason: Optional[str] = None
