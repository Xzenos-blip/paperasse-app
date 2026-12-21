"""Calculs de dates pour les échéances récurrentes."""

import calendar
from datetime import date

from paperasse.models import Periodicite

MOIS_PAR_PERIODE = {
    Periodicite.MENSUELLE: 1,
    Periodicite.TRIMESTRIELLE: 3,
    Periodicite.ANNUELLE: 12,
}


def ajouter_mois(d: date, mois: int) -> date:
    """Ajoute des mois en restant dans le mois cible (31 janvier + 1 mois = 28 ou 29 février)."""
    index = d.month - 1 + mois
    annee, mois_cible = d.year + index // 12, index % 12 + 1
    dernier_jour = calendar.monthrange(annee, mois_cible)[1]
    return date(annee, mois_cible, min(d.day, dernier_jour))


def prochaine_occurrence(d: date, periodicite: Periodicite, aujourd_hui: date) -> date:
    """Première occurrence >= aujourd'hui. Une échéance non récurrente reste inchangée."""
    if periodicite == Periodicite.AUCUNE or d >= aujourd_hui:
        return d
    pas = MOIS_PAR_PERIODE[periodicite]
    k = 1
    while ajouter_mois(d, pas * k) < aujourd_hui:
        k += 1
    return ajouter_mois(d, pas * k)
