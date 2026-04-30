from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class ProspectOut(BaseModel):
    id: str
    company_name: str
    company_domain: str
    industry: Optional[str] = None
    revenue_band: Optional[str] = None
    geography: Optional[str] = None
    contact_name: str
    contact_role: Optional[str] = None
    contact_email: Optional[str] = None
    contact_email_verified: Optional[bool] = None
    linkedin_url: Optional[str] = None
    pipeline_stage: str
    enrichment_status: Optional[str] = None
    disqualification_flags: Optional[dict] = None
    source: str
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}
