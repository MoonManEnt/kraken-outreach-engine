"""outreach_indexes

Revision ID: 0002
Revises: 0001
Create Date: 2026-05-02
"""
from alembic import op

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_outbound_status_sent_at",
        "outbound_messages",
        ["status", "sent_at"],
    )
    op.create_index(
        "ix_outbound_prospect_status",
        "outbound_messages",
        ["prospect_id", "status"],
    )


def downgrade() -> None:
    op.drop_index("ix_outbound_prospect_status", table_name="outbound_messages")
    op.drop_index("ix_outbound_status_sent_at", table_name="outbound_messages")
