"""add public_id to news_analyses

Revision ID: 0009
Revises: 0008
Create Date: 2026-12-02
"""

import secrets

import sqlalchemy as sa
from alembic import op

revision = "0009"
down_revision = "0008"
branch_labels = None
depends_on = None

# Mesmo formato de app.models.news_analysis_model.new_public_id; copiado para a migração não mudar com o app
PUBLIC_ID_BYTES = 16


def upgrade() -> None:
    # Identificador aleatório do link da análise, para o id sequencial deixar de ser enumerável
    op.add_column("news_analyses", sa.Column("public_id", sa.String(32), nullable=True))
    analyses = sa.table("news_analyses", sa.column("id", sa.Integer), sa.column("public_id", sa.String))
    connection = op.get_bind()
    for (analysis_id,) in connection.execute(sa.select(analyses.c.id)).all():
        connection.execute(
            analyses.update()
            .where(analyses.c.id == analysis_id)
            .values(public_id=secrets.token_urlsafe(PUBLIC_ID_BYTES))
        )
    op.alter_column("news_analyses", "public_id", nullable=False)
    op.create_unique_constraint("uq_news_analyses_public_id", "news_analyses", ["public_id"])


def downgrade() -> None:
    op.drop_constraint("uq_news_analyses_public_id", "news_analyses", type_="unique")
    op.drop_column("news_analyses", "public_id")
