"""add feed_items (índice local dos feeds RSS)

Revision ID: 0010
Revises: 0009
Create Date: 2026-12-07
"""

import sqlalchemy as sa
from alembic import op

revision = "0010"
down_revision = "0009"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "feed_items",
        sa.Column("id", sa.Integer(), primary_key=True, autoincrement=True),
        sa.Column("source_key", sa.String(50), nullable=False),
        sa.Column("title", sa.String(500), nullable=False),
        sa.Column("url", sa.String(2048), nullable=False),
        sa.Column("search_text", sa.String(502), nullable=False),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("published_on", sa.Date(), nullable=False),
        sa.Column("fetched_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("url", name="uq_feed_items_url"),
    )
    op.create_index("ix_feed_items_source_key", "feed_items", ["source_key"])
    op.create_index("ix_feed_items_published_at", "feed_items", ["published_at"])
    op.create_index("ix_feed_items_published_on", "feed_items", ["published_on"])


def downgrade() -> None:
    op.drop_index("ix_feed_items_published_on", table_name="feed_items")
    op.drop_index("ix_feed_items_published_at", table_name="feed_items")
    op.drop_index("ix_feed_items_source_key", table_name="feed_items")
    op.drop_table("feed_items")
