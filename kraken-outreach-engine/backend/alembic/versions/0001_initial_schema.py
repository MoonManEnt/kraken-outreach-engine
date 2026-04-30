"""initial schema

Revision ID: 0001
Revises:
Create Date: 2026-04-29
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.execute("CREATE EXTENSION IF NOT EXISTS vector")
    op.execute("CREATE EXTENSION IF NOT EXISTS pgcrypto")

    op.create_table(
        "prospects",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        sa.Column("company_name", sa.Text, nullable=False),
        sa.Column("company_domain", sa.Text, nullable=False),
        sa.Column("industry", sa.Text),
        sa.Column("revenue_band", sa.Text),
        sa.Column("geography", sa.Text),
        sa.Column("contact_name", sa.Text, nullable=False),
        sa.Column("contact_role", sa.Text),
        sa.Column("contact_email", sa.Text),
        sa.Column("contact_email_verified", sa.Boolean, server_default="false"),
        sa.Column("contact_phone", sa.Text),
        sa.Column("linkedin_url", sa.Text),
        sa.Column("twitter_handle", sa.Text),
        sa.Column("pipeline_stage", sa.Text, nullable=False, server_default="Discovered"),
        sa.Column("enrichment_status", sa.Text),
        sa.Column("disqualification_flags", JSONB),
        sa.Column("source", sa.Text, nullable=False),
        sa.Column("source_metadata", JSONB),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column("updated_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.UniqueConstraint("company_domain", "contact_name"),
    )
    op.create_index("ix_prospects_pipeline_stage", "prospects", ["pipeline_stage"])
    op.create_index("ix_prospects_company_domain", "prospects", ["company_domain"])

    op.create_table(
        "outbound_messages",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        sa.Column("prospect_id", UUID(as_uuid=False), sa.ForeignKey("prospects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("channel", sa.Text, nullable=False),
        sa.Column("subject", sa.Text),
        sa.Column("body", sa.Text, nullable=False),
        sa.Column("generated_by_agent", sa.Text, nullable=False),
        sa.Column("status", sa.Text, nullable=False, server_default="pending_approval"),
        sa.Column("sequence_step", sa.Integer),
        sa.Column("thread_id", sa.Text),
        sa.Column("message_id", sa.Text),
        sa.Column("scheduled_for", sa.TIMESTAMP(timezone=True)),
        sa.Column("sent_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("approved_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("approved_by", sa.Text),
        sa.Column("edited_before_send", sa.Boolean, server_default="false"),
        sa.Column("failure_reason", sa.Text),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_outbound_messages_prospect_id", "outbound_messages", ["prospect_id"])
    op.create_index("ix_outbound_messages_status", "outbound_messages", ["status"])

    op.create_table(
        "inbound_messages",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        sa.Column("prospect_id", UUID(as_uuid=False), sa.ForeignKey("prospects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("channel", sa.Text, nullable=False),
        sa.Column("thread_id", sa.Text),
        sa.Column("message_id", sa.Text, unique=True),
        sa.Column("subject", sa.Text),
        sa.Column("body", sa.Text, nullable=False),
        sa.Column("received_at", sa.TIMESTAMP(timezone=True), nullable=False),
        sa.Column("classification", sa.Text),
        sa.Column("classification_confidence", sa.Numeric(3, 2)),
        sa.Column("triggered_pipeline_change", sa.Text),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "agent_runs",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        sa.Column("agent_name", sa.Text, nullable=False),
        sa.Column("trigger_source", sa.Text, nullable=False),
        sa.Column("input_payload", JSONB),
        sa.Column("output_summary", JSONB),
        sa.Column("prospects_affected", sa.Integer),
        sa.Column("status", sa.Text, nullable=False),
        sa.Column("error_message", sa.Text),
        sa.Column("duration_ms", sa.Integer),
        sa.Column("started_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
        sa.Column("completed_at", sa.TIMESTAMP(timezone=True)),
    )
    op.create_index("ix_agent_runs_agent_name", "agent_runs", ["agent_name"])
    op.create_index("ix_agent_runs_started_at", "agent_runs", ["started_at"])

    op.create_table(
        "pipeline_transitions",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        sa.Column("prospect_id", UUID(as_uuid=False), sa.ForeignKey("prospects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("from_stage", sa.Text),
        sa.Column("to_stage", sa.Text, nullable=False),
        sa.Column("triggered_by", sa.Text, nullable=False),
        sa.Column("reason", sa.Text),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )
    op.create_index("ix_pipeline_transitions_prospect_id", "pipeline_transitions", ["prospect_id"])

    op.create_table(
        "icp_definitions",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        sa.Column("name", sa.Text, nullable=False),
        sa.Column("industry_filters", JSONB),
        sa.Column("revenue_band_filters", JSONB),
        sa.Column("geography_filters", JSONB),
        sa.Column("role_title_filters", JSONB),
        sa.Column("active", sa.Boolean, server_default="true"),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )

    op.create_table(
        "knowledge_chunks",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        sa.Column("source_document", sa.Text, nullable=False),
        sa.Column("chunk_text", sa.Text, nullable=False),
        sa.Column("metadata", JSONB),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )
    op.execute("ALTER TABLE knowledge_chunks ADD COLUMN embedding vector(1536)")

    op.create_table(
        "proposals",
        sa.Column("id", UUID(as_uuid=False), primary_key=True),
        sa.Column("prospect_id", UUID(as_uuid=False), sa.ForeignKey("prospects.id", ondelete="CASCADE"), nullable=False),
        sa.Column("scope_summary", sa.Text, nullable=False),
        sa.Column("arm_services_included", JSONB),
        sa.Column("proposed_pricing", JSONB),
        sa.Column("document_path", sa.Text),
        sa.Column("status", sa.Text, nullable=False, server_default="draft"),
        sa.Column("sent_at", sa.TIMESTAMP(timezone=True)),
        sa.Column("created_at", sa.TIMESTAMP(timezone=True), server_default=sa.func.now()),
    )


def downgrade():
    for table in ["proposals", "knowledge_chunks", "icp_definitions", "pipeline_transitions",
                  "agent_runs", "inbound_messages", "outbound_messages", "prospects"]:
        op.drop_table(table)
    op.execute("DROP EXTENSION IF EXISTS vector")
    op.execute("DROP EXTENSION IF EXISTS pgcrypto")
