"""Applique les migrations de la base de données (commande paperasse-migrate)."""

import logging
from pathlib import Path

from alembic import command
from alembic.config import Config

from paperasse.config import get_settings
from paperasse.logging_setup import setup_logging

logger = logging.getLogger(__name__)


def alembic_config() -> Config:
    config = Config()
    config.set_main_option("script_location", str(Path(__file__).parent / "migrations"))
    return config


def main() -> None:
    setup_logging(get_settings().log_level)
    logger.info("Application des migrations")
    command.upgrade(alembic_config(), "head")
    logger.info("Migrations à jour")


if __name__ == "__main__":
    main()
