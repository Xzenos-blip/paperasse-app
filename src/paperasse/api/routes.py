"""Routes métier : /api/echeances et /api/resume."""

from datetime import date, timedelta
from decimal import Decimal

from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from paperasse.db import get_session
from paperasse.models import Categorie, Echeance, Periodicite
from paperasse.schemas import EcheanceCreate, EcheanceOut, EcheanceUpdate, Resume

router = APIRouter(prefix="/api")

PERIODES_PAR_AN = {
    Periodicite.MENSUELLE: 12,
    Periodicite.TRIMESTRIELLE: 4,
    Periodicite.ANNUELLE: 1,
}


def _trouver(session: Session, echeance_id: int) -> Echeance:
    echeance = session.get(Echeance, echeance_id)
    if echeance is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Échéance introuvable")
    return echeance


@router.get("/echeances", response_model=list[EcheanceOut])
def lister(
    categorie: Categorie | None = Query(default=None),
    session: Session = Depends(get_session),
) -> list[Echeance]:
    requete = select(Echeance).order_by(Echeance.date_echeance, Echeance.id)
    if categorie is not None:
        requete = requete.where(Echeance.categorie == categorie)
    return list(session.scalars(requete))


@router.post("/echeances", response_model=EcheanceOut, status_code=status.HTTP_201_CREATED)
def creer(donnees: EcheanceCreate, session: Session = Depends(get_session)) -> Echeance:
    echeance = Echeance(**donnees.model_dump())
    session.add(echeance)
    session.commit()
    session.refresh(echeance)
    return echeance


@router.get("/echeances/{echeance_id}", response_model=EcheanceOut)
def lire(echeance_id: int, session: Session = Depends(get_session)) -> Echeance:
    return _trouver(session, echeance_id)


@router.patch("/echeances/{echeance_id}", response_model=EcheanceOut)
def modifier(
    echeance_id: int, donnees: EcheanceUpdate, session: Session = Depends(get_session)
) -> Echeance:
    echeance = _trouver(session, echeance_id)
    for champ, valeur in donnees.model_dump(exclude_unset=True).items():
        setattr(echeance, champ, valeur)
    session.commit()
    session.refresh(echeance)
    return echeance


@router.delete("/echeances/{echeance_id}", status_code=status.HTTP_204_NO_CONTENT)
def supprimer(echeance_id: int, session: Session = Depends(get_session)) -> Response:
    session.delete(_trouver(session, echeance_id))
    session.commit()
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get("/resume", response_model=Resume)
def resume(
    jours: int = Query(default=60, ge=1, le=365),
    session: Session = Depends(get_session),
) -> Resume:
    echeances = list(session.scalars(select(Echeance)))

    cout_annuel = sum(
        (
            e.montant * PERIODES_PAR_AN[e.periodicite]
            for e in echeances
            if e.categorie == Categorie.ABONNEMENT
            and e.montant is not None
            and e.periodicite in PERIODES_PAR_AN
        ),
        Decimal("0"),
    )

    par_categorie = {c.value: 0 for c in Categorie}
    for e in echeances:
        par_categorie[e.categorie.value] += 1

    aujourd_hui = date.today()
    limite = aujourd_hui + timedelta(days=jours)
    prochaines = sorted(
        (e for e in echeances if aujourd_hui <= e.date_echeance <= limite),
        key=lambda e: e.date_echeance,
    )

    return Resume(
        cout_mensuel=(cout_annuel / 12).quantize(Decimal("0.01")),
        cout_annuel=cout_annuel.quantize(Decimal("0.01")),
        par_categorie=par_categorie,
        prochaines=[EcheanceOut.model_validate(e) for e in prochaines],
    )
