from datetime import date
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from paperasse.dates import ajouter_mois, prochaine_occurrence
from paperasse.models import Categorie, Echeance, Periodicite, RappelEnvoye
from paperasse.worker.main import envoyer_rappels, executer_cycle, reporter_recurrentes

AUJOURD_HUI = date(2027, 3, 15)


class FauxNotifier:
    def __init__(self, en_panne=False):
        self.messages = []
        self.en_panne = en_panne

    def envoyer(self, titre, message):
        if self.en_panne:
            raise RuntimeError("serveur injoignable")
        self.messages.append((titre, message))


def _ajouter(engine, **champs):
    donnees = {
        "nom": "Assurance auto",
        "categorie": Categorie.DOCUMENT,
        "date_echeance": date(2027, 4, 1),
        "periodicite": Periodicite.AUCUNE,
        "rappel_jours_avant": 30,
    }
    donnees.update(champs)
    with Session(engine) as session:
        e = Echeance(**donnees)
        session.add(e)
        session.commit()
        return e.id


def test_ajouter_mois_fin_de_mois():
    assert ajouter_mois(date(2027, 1, 31), 1) == date(2027, 2, 28)
    assert ajouter_mois(date(2028, 1, 31), 1) == date(2028, 2, 29)
    assert ajouter_mois(date(2027, 11, 15), 3) == date(2028, 2, 15)


def test_prochaine_occurrence():
    assert prochaine_occurrence(date(2027, 1, 10), Periodicite.MENSUELLE, AUJOURD_HUI) == date(
        2027, 4, 10
    )
    assert prochaine_occurrence(date(2026, 3, 20), Periodicite.ANNUELLE, AUJOURD_HUI) == date(
        2027, 3, 20
    )
    assert prochaine_occurrence(date(2027, 1, 1), Periodicite.AUCUNE, AUJOURD_HUI) == date(
        2027, 1, 1
    )


def test_report_des_echeances_recurrentes(base_de_donnees):
    recurrente = _ajouter(
        base_de_donnees, date_echeance=date(2027, 2, 1), periodicite=Periodicite.MENSUELLE
    )
    ponctuelle = _ajouter(base_de_donnees, date_echeance=date(2027, 2, 1))
    with Session(base_de_donnees) as session:
        assert reporter_recurrentes(session, AUJOURD_HUI) == 1
        assert session.get(Echeance, recurrente).date_echeance == date(2027, 4, 1)
        assert session.get(Echeance, ponctuelle).date_echeance == date(2027, 2, 1)


def test_rappel_envoye_une_seule_fois(base_de_donnees):
    _ajouter(base_de_donnees, montant=Decimal("420.00"))  # le 1er avril, rappel 30 jours avant
    _ajouter(base_de_donnees, nom="Passeport", date_echeance=date(2027, 9, 1))  # trop tôt
    notifier = FauxNotifier()
    with Session(base_de_donnees) as session:
        assert envoyer_rappels(session, notifier, AUJOURD_HUI) == 1
        assert envoyer_rappels(session, notifier, AUJOURD_HUI) == 0
    titre, message = notifier.messages[0]
    assert titre == "Échéance : Assurance auto"
    assert "01/04/2027" in message and "dans 17 jours" in message and "420.00 €" in message


def test_echec_d_envoi_reessaye(base_de_donnees):
    _ajouter(base_de_donnees)
    with Session(base_de_donnees) as session:
        assert envoyer_rappels(session, FauxNotifier(en_panne=True), AUJOURD_HUI) == 0
        assert session.scalars(select(RappelEnvoye)).first() is None
        assert envoyer_rappels(session, FauxNotifier(), AUJOURD_HUI) == 1


def test_nouveau_rappel_apres_report(base_de_donnees):
    _ajouter(
        base_de_donnees,
        date_echeance=date(2027, 3, 20),
        periodicite=Periodicite.MENSUELLE,
        rappel_jours_avant=7,
    )
    notifier = FauxNotifier()
    executer_cycle(notifier, AUJOURD_HUI)  # rappel pour le 20 mars
    executer_cycle(notifier, date(2027, 3, 25))  # reporté au 20 avril, hors fenêtre
    executer_cycle(notifier, date(2027, 4, 14))  # rappel pour le 20 avril
    assert len(notifier.messages) == 2
