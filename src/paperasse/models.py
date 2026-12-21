"""Tables de la base de données."""

import enum
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Date,
    DateTime,
    Enum,
    ForeignKey,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from paperasse.db import Base


class Categorie(enum.StrEnum):
    ABONNEMENT = "abonnement"
    GARANTIE = "garantie"
    DOCUMENT = "document"
    ENTRETIEN = "entretien"
    AUTRE = "autre"


class Periodicite(enum.StrEnum):
    AUCUNE = "aucune"
    MENSUELLE = "mensuelle"
    TRIMESTRIELLE = "trimestrielle"
    ANNUELLE = "annuelle"


def _enum(cls: type[enum.Enum]) -> Enum:
    # Stocké en texte (pas de type ENUM PostgreSQL) : plus simple à faire évoluer
    return Enum(
        cls,
        native_enum=False,
        length=20,
        values_callable=lambda e: [m.value for m in e],
    )


class Echeance(Base):
    __tablename__ = "echeances"

    id: Mapped[int] = mapped_column(primary_key=True)
    nom: Mapped[str] = mapped_column(String(200))
    categorie: Mapped[Categorie] = mapped_column(_enum(Categorie))
    date_echeance: Mapped[date] = mapped_column(Date, index=True)
    periodicite: Mapped[Periodicite] = mapped_column(_enum(Periodicite), default=Periodicite.AUCUNE)
    montant: Mapped[Decimal | None] = mapped_column(Numeric(10, 2))
    rappel_jours_avant: Mapped[int] = mapped_column(default=30)
    notes: Mapped[str | None] = mapped_column(Text)
    cree_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    modifie_le: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    rappels: Mapped[list["RappelEnvoye"]] = relationship(
        back_populates="echeance", cascade="all, delete-orphan"
    )


class RappelEnvoye(Base):
    """Trace des rappels envoyés, pour n'envoyer qu'un rappel par occurrence d'échéance."""

    __tablename__ = "rappels_envoyes"
    __table_args__ = (UniqueConstraint("echeance_id", "date_echeance"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    echeance_id: Mapped[int] = mapped_column(ForeignKey("echeances.id", ondelete="CASCADE"))
    date_echeance: Mapped[date] = mapped_column(Date)
    envoye_le: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    echeance: Mapped[Echeance] = relationship(back_populates="rappels")
