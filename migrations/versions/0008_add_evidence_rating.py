"""add rating to evidences

Revision ID: 0008
Revises: 0007
Create Date: 2026-11-26
"""
import sqlalchemy as sa
from alembic import op

revision = "0008"
down_revision = "0007"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Classificação da agência ("Falso", "Enganoso") vinda da Google Fact Check Tools API
    op.add_column("evidences", sa.Column("rating", sa.String(255)))


def downgrade() -> None:
    op.drop_column("evidences", "rating")
