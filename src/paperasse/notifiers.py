"""Canaux d'envoi des rappels."""

import logging
from typing import Protocol

import httpx

from paperasse.config import Settings

logger = logging.getLogger(__name__)


class Notifier(Protocol):
    def envoyer(self, titre: str, message: str) -> None: ...


class LogNotifier:
    """Écrit le rappel dans les journaux (utile en développement)."""

    def envoyer(self, titre: str, message: str) -> None:
        logger.info("Rappel", extra={"titre": titre, "contenu": message})


class NtfyNotifier:
    """Notification sur téléphone via ntfy (https://ntfy.sh ou serveur auto-hébergé)."""

    def __init__(self, serveur: str, sujet: str) -> None:
        self.serveur = serveur.rstrip("/")
        self.sujet = sujet

    def envoyer(self, titre: str, message: str) -> None:
        reponse = httpx.post(
            self.serveur,
            json={"topic": self.sujet, "title": titre, "message": message, "tags": ["calendar"]},
            timeout=10,
        )
        reponse.raise_for_status()


def construire_notifier(settings: Settings) -> Notifier:
    if settings.notifier == "log":
        return LogNotifier()
    if settings.notifier == "ntfy":
        if not settings.ntfy_topic:
            raise ValueError("PAPERASSE_NTFY_TOPIC est obligatoire avec le notifier ntfy")
        return NtfyNotifier(settings.ntfy_server, settings.ntfy_topic)
    raise ValueError(f"Notifier inconnu : {settings.notifier}")
