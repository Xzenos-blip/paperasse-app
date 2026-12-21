"""Worker de rappels.

À chaque cycle :
1. les échéances récurrentes passées sont reportées à leur prochaine occurrence ;
2. un rappel est envoyé pour chaque échéance entrée dans sa fenêtre de rappel,
   une seule fois par occurrence.

Modes : boucle continue (par défaut) ou un seul cycle avec --once (pour un CronJob Kubernetes).
"""

import argparse
import logging
import signal
import threading
from datetime import date, timedelta

from sqlalchemy import select
from sqlalchemy.orm import Session

from paperasse.config import get_settings
from paperasse.dates import prochaine_occurrence
from paperasse.db import get_engine
from paperasse.logging_setup import setup_logging
from paperasse.models import Echeance, Periodicite, RappelEnvoye
from paperasse.notifiers import Notifier, construire_notifier

logger = logging.getLogger(__name__)

arret_demande = threading.Event()


def reporter_recurrentes(session: Session, aujourd_hui: date) -> int:
    requete = select(Echeance).where(
        Echeance.periodicite != Periodicite.AUCUNE, Echeance.date_echeance < aujourd_hui
    )
    nombre = 0
    for e in session.scalars(requete):
        ancienne = e.date_echeance
        e.date_echeance = prochaine_occurrence(ancienne, e.periodicite, aujourd_hui)
        logger.info(
            "Échéance reportée",
            extra={
                "echeance_id": e.id,
                "ancienne_date": ancienne,
                "nouvelle_date": e.date_echeance,
            },
        )
        nombre += 1
    session.commit()
    return nombre


def _message(e: Echeance, aujourd_hui: date) -> str:
    jours = (e.date_echeance - aujourd_hui).days
    quand = "aujourd'hui" if jours == 0 else f"dans {jours} jour{'s' if jours > 1 else ''}"
    texte = f"{e.nom} ({e.categorie.value}) : échéance le {e.date_echeance:%d/%m/%Y}, {quand}."
    if e.montant is not None:
        texte += f" Montant : {e.montant} €."
    return texte


def envoyer_rappels(session: Session, notifier: Notifier, aujourd_hui: date) -> int:
    # Fenêtre de rappel maximale : 365 jours (limite de rappel_jours_avant)
    requete = select(Echeance).where(
        Echeance.date_echeance >= aujourd_hui,
        Echeance.date_echeance <= aujourd_hui + timedelta(days=365),
    )
    deja_envoyes = {(r.echeance_id, r.date_echeance) for r in session.scalars(select(RappelEnvoye))}
    envoyes = 0
    for e in session.scalars(requete):
        if e.date_echeance - timedelta(days=e.rappel_jours_avant) > aujourd_hui:
            continue
        if (e.id, e.date_echeance) in deja_envoyes:
            continue
        try:
            notifier.envoyer(f"Échéance : {e.nom}", _message(e, aujourd_hui))
        except Exception:
            # On réessaiera au prochain cycle
            logger.exception("Échec d'envoi du rappel", extra={"echeance_id": e.id})
            continue
        session.add(RappelEnvoye(echeance_id=e.id, date_echeance=e.date_echeance))
        session.commit()
        envoyes += 1
        logger.info("Rappel envoyé", extra={"echeance_id": e.id})
    return envoyes


def executer_cycle(notifier: Notifier, aujourd_hui: date | None = None) -> None:
    aujourd_hui = aujourd_hui or date.today()
    with Session(get_engine()) as session:
        reportees = reporter_recurrentes(session, aujourd_hui)
        envoyes = envoyer_rappels(session, notifier, aujourd_hui)
    logger.info("Cycle terminé", extra={"reportees": reportees, "rappels_envoyes": envoyes})


def _sur_signal(signum: int, _frame: object) -> None:
    logger.info("Arrêt demandé", extra={"signal": signal.Signals(signum).name})
    arret_demande.set()


def main() -> None:
    parser = argparse.ArgumentParser(description="Worker de rappels Paperasse")
    parser.add_argument("--once", action="store_true", help="exécuter un seul cycle puis quitter")
    args = parser.parse_args()

    settings = get_settings()
    setup_logging(settings.log_level)
    notifier = construire_notifier(settings)

    # SIGTERM est envoyé par Docker et Kubernetes pour arrêter le conteneur
    signal.signal(signal.SIGTERM, _sur_signal)
    signal.signal(signal.SIGINT, _sur_signal)

    logger.info(
        "Démarrage du worker",
        extra={"notifier": settings.notifier, "intervalle": settings.worker_interval_seconds},
    )
    while not arret_demande.is_set():
        try:
            executer_cycle(notifier)
        except Exception:
            logger.exception("Échec du cycle")
            if args.once:
                raise SystemExit(1) from None
        if args.once:
            break
        arret_demande.wait(settings.worker_interval_seconds)
    logger.info("Worker arrêté")


if __name__ == "__main__":
    main()
