"""Tables initiales : échéances et rappels envoyés

Revision ID: 0001
Revises:
Create Date: 2026-12-21
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None

CATEGORIES = ("abonnement", "garantie", "document", "entretien", "autre")
PERIODICITES = ("aucune", "mensuelle", "trimestrielle", "annuelle")


def upgrade() -> None:
    op.create_table(
        "echeances",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("nom", sa.String(200), nullable=False),
        sa.Column(
            "categorie",
            sa.Enum(*CATEGORIES, name="categorie", native_enum=False, length=20),
            nullable=False,
        ),
        sa.Column("date_echeance", sa.Date(), nullable=False),
        sa.Column(
            "periodicite",
            sa.Enum(*PERIODICITES, name="periodicite", native_enum=False, length=20),
            nullable=False,
        ),
        sa.Column("montant", sa.Numeric(10, 2), nullable=True),
        sa.Column("rappel_jours_avant", sa.Integer(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column(
            "cree_le", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.Column(
            "modifie_le", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
    )
    op.create_index("ix_echeances_date_echeance", "echeances", ["date_echeance"])

    op.create_table(
        "rappels_envoyes",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column(
            "echeance_id",
            sa.Integer(),
            sa.ForeignKey("echeances.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("date_echeance", sa.Date(), nullable=False),
        sa.Column(
            "envoye_le", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False
        ),
        sa.UniqueConstraint("echeance_id", "date_echeance"),
    )


def downgrade() -> None:
    op.drop_table("rappels_envoyes")
    op.drop_index("ix_echeances_date_echeance", table_name="echeances")
    op.drop_table("echeances")
