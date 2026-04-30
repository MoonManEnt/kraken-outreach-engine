import uuid
from datetime import datetime, UTC
from decimal import Decimal
from typing import Optional
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class Base(DeclarativeBase):
    pass


def _uuid():
    return str(uuid.uuid4())


class Prospect(Base):
    __tablename__ = "prospects"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    company_name: Mapped[str] = mapped_column(sa.Text, nullable=False)
    company_domain: Mapped[str] = mapped_column(sa.Text, nullable=False)
    industry: Mapped[Optional[str]] = mapped_column(sa.Text)
    revenue_band: Mapped[Optional[str]] = mapped_column(sa.Text)
    geography: Mapped[Optional[str]] = mapped_column(sa.Text)
    contact_name: Mapped[str] = mapped_column(sa.Text, nullable=False)
    contact_role: Mapped[Optional[str]] = mapped_column(sa.Text)
    contact_email: Mapped[Optional[str]] = mapped_column(sa.Text)
    contact_email_verified: Mapped[bool] = mapped_column(sa.Boolean, default=False)
    contact_phone: Mapped[Optional[str]] = mapped_column(sa.Text)
    linkedin_url: Mapped[Optional[str]] = mapped_column(sa.Text)
    twitter_handle: Mapped[Optional[str]] = mapped_column(sa.Text)
    pipeline_stage: Mapped[str] = mapped_column(sa.Text, nullable=False, default="Discovered")
    enrichment_status: Mapped[Optional[str]] = mapped_column(sa.Text)
    disqualification_flags: Mapped[Optional[dict]] = mapped_column(JSONB)
    source: Mapped[str] = mapped_column(sa.Text, nullable=False)
    source_metadata: Mapped[Optional[dict]] = mapped_column(JSONB)
    created_at: Mapped[datetime] = mapped_column(sa.TIMESTAMP(timezone=True), default=lambda: datetime.now(UTC))
    updated_at: Mapped[datetime] = mapped_column(sa.TIMESTAMP(timezone=True), default=lambda: datetime.now(UTC), onupdate=lambda: datetime.now(UTC))

    __table_args__ = (sa.UniqueConstraint("company_domain", "contact_name"),)


class OutboundMessage(Base):
    __tablename__ = "outbound_messages"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    prospect_id: Mapped[str] = mapped_column(sa.ForeignKey("prospects.id", ondelete="CASCADE"))
    channel: Mapped[str] = mapped_column(sa.Text, nullable=False)
    subject: Mapped[Optional[str]] = mapped_column(sa.Text)
    body: Mapped[str] = mapped_column(sa.Text, nullable=False)
    generated_by_agent: Mapped[str] = mapped_column(sa.Text, nullable=False)
    status: Mapped[str] = mapped_column(sa.Text, nullable=False, default="pending_approval")
    sequence_step: Mapped[Optional[int]] = mapped_column(sa.Integer)
    thread_id: Mapped[Optional[str]] = mapped_column(sa.Text)
    message_id: Mapped[Optional[str]] = mapped_column(sa.Text)
    scheduled_for: Mapped[Optional[datetime]] = mapped_column(sa.TIMESTAMP(timezone=True))
    sent_at: Mapped[Optional[datetime]] = mapped_column(sa.TIMESTAMP(timezone=True))
    approved_at: Mapped[Optional[datetime]] = mapped_column(sa.TIMESTAMP(timezone=True))
    approved_by: Mapped[Optional[str]] = mapped_column(sa.Text)
    edited_before_send: Mapped[bool] = mapped_column(sa.Boolean, default=False)
    failure_reason: Mapped[Optional[str]] = mapped_column(sa.Text)
    created_at: Mapped[datetime] = mapped_column(sa.TIMESTAMP(timezone=True), default=lambda: datetime.now(UTC))


class InboundMessage(Base):
    __tablename__ = "inbound_messages"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    prospect_id: Mapped[str] = mapped_column(sa.ForeignKey("prospects.id", ondelete="CASCADE"))
    channel: Mapped[str] = mapped_column(sa.Text, nullable=False)
    thread_id: Mapped[Optional[str]] = mapped_column(sa.Text)
    message_id: Mapped[Optional[str]] = mapped_column(sa.Text, unique=True)
    subject: Mapped[Optional[str]] = mapped_column(sa.Text)
    body: Mapped[str] = mapped_column(sa.Text, nullable=False)
    received_at: Mapped[datetime] = mapped_column(sa.TIMESTAMP(timezone=True), nullable=False)
    classification: Mapped[Optional[str]] = mapped_column(sa.Text)
    classification_confidence: Mapped[Optional[Decimal]] = mapped_column(sa.Numeric(3, 2))
    triggered_pipeline_change: Mapped[Optional[str]] = mapped_column(sa.Text)
    created_at: Mapped[datetime] = mapped_column(sa.TIMESTAMP(timezone=True), default=lambda: datetime.now(UTC))


class AgentRun(Base):
    __tablename__ = "agent_runs"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    agent_name: Mapped[str] = mapped_column(sa.Text, nullable=False)
    trigger_source: Mapped[str] = mapped_column(sa.Text, nullable=False)
    input_payload: Mapped[Optional[dict]] = mapped_column(JSONB)
    output_summary: Mapped[Optional[dict]] = mapped_column(JSONB)
    prospects_affected: Mapped[Optional[int]] = mapped_column(sa.Integer)
    status: Mapped[str] = mapped_column(sa.Text, nullable=False)
    error_message: Mapped[Optional[str]] = mapped_column(sa.Text)
    duration_ms: Mapped[Optional[int]] = mapped_column(sa.Integer)
    started_at: Mapped[datetime] = mapped_column(sa.TIMESTAMP(timezone=True), default=lambda: datetime.now(UTC))
    completed_at: Mapped[Optional[datetime]] = mapped_column(sa.TIMESTAMP(timezone=True))


class PipelineTransition(Base):
    __tablename__ = "pipeline_transitions"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    prospect_id: Mapped[str] = mapped_column(sa.ForeignKey("prospects.id", ondelete="CASCADE"))
    from_stage: Mapped[Optional[str]] = mapped_column(sa.Text)
    to_stage: Mapped[str] = mapped_column(sa.Text, nullable=False)
    triggered_by: Mapped[str] = mapped_column(sa.Text, nullable=False)
    reason: Mapped[Optional[str]] = mapped_column(sa.Text)
    created_at: Mapped[datetime] = mapped_column(sa.TIMESTAMP(timezone=True), default=lambda: datetime.now(UTC))


class ICPDefinition(Base):
    __tablename__ = "icp_definitions"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    name: Mapped[str] = mapped_column(sa.Text, nullable=False)
    industry_filters: Mapped[Optional[dict]] = mapped_column(JSONB)
    revenue_band_filters: Mapped[Optional[dict]] = mapped_column(JSONB)
    geography_filters: Mapped[Optional[dict]] = mapped_column(JSONB)
    role_title_filters: Mapped[Optional[dict]] = mapped_column(JSONB)
    active: Mapped[bool] = mapped_column(sa.Boolean, default=True)
    created_at: Mapped[datetime] = mapped_column(sa.TIMESTAMP(timezone=True), default=lambda: datetime.now(UTC))


class KnowledgeChunk(Base):
    __tablename__ = "knowledge_chunks"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    source_document: Mapped[str] = mapped_column(sa.Text, nullable=False)
    chunk_text: Mapped[str] = mapped_column(sa.Text, nullable=False)
    metadata_: Mapped[Optional[dict]] = mapped_column("metadata", JSONB)
    created_at: Mapped[datetime] = mapped_column(sa.TIMESTAMP(timezone=True), default=lambda: datetime.now(UTC))


class Proposal(Base):
    __tablename__ = "proposals"

    id: Mapped[str] = mapped_column(UUID(as_uuid=False), primary_key=True, default=_uuid)
    prospect_id: Mapped[str] = mapped_column(sa.ForeignKey("prospects.id", ondelete="CASCADE"))
    scope_summary: Mapped[str] = mapped_column(sa.Text, nullable=False)
    arm_services_included: Mapped[Optional[dict]] = mapped_column(JSONB)
    proposed_pricing: Mapped[Optional[dict]] = mapped_column(JSONB)
    document_path: Mapped[Optional[str]] = mapped_column(sa.Text)
    status: Mapped[str] = mapped_column(sa.Text, nullable=False, default="draft")
    sent_at: Mapped[Optional[datetime]] = mapped_column(sa.TIMESTAMP(timezone=True))
    created_at: Mapped[datetime] = mapped_column(sa.TIMESTAMP(timezone=True), default=lambda: datetime.now(UTC))
