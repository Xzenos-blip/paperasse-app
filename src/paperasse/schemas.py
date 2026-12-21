"""Formats d'entrée et de sortie de l'API."""

from datetime import date
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field

from paperasse.models import Categorie, Periodicite


class EcheanceBase(BaseModel):
    nom: str = Field(min_length=1, max_length=200)
    categorie: Categorie
    date_echeance: date
    periodicite: Periodicite = Periodicite.AUCUNE
    montant: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    rappel_jours_avant: int = Field(default=30, ge=0, le=365)
    notes: str | None = None


class EcheanceCreate(EcheanceBase):
    pass


class EcheanceUpdate(BaseModel):
    nom: str | None = Field(default=None, min_length=1, max_length=200)
    categorie: Categorie | None = None
    date_echeance: date | None = None
    periodicite: Periodicite | None = None
    montant: Decimal | None = Field(default=None, ge=0, max_digits=10, decimal_places=2)
    rappel_jours_avant: int | None = Field(default=None, ge=0, le=365)
    notes: str | None = None


class EcheanceOut(EcheanceBase):
    model_config = ConfigDict(from_attributes=True)

    id: int


class Resume(BaseModel):
    cout_mensuel: Decimal
    cout_annuel: Decimal
    par_categorie: dict[str, int]
    prochaines: list[EcheanceOut]
