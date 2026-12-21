"""Environnement Alembic : l'URL de la base vient de PAPERASSE_DATABASE_URL."""

from alembic import context
from sqlalchemy import create_engine

from paperasse import models  # noqa: F401  (enregistre les tables)
from paperasse.config import get_settings
from paperasse.db import Base

target_metadata = Base.metadata


def run_migrations_offline() -> None:
    context.configure(
        url=get_settings().database_url,
        target_metadata=target_metadata,
        literal_binds=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    engine = create_engine(get_settings().database_url)
    with engine.connect() as connexion:
        context.configure(connection=connexion, target_metadata=target_metadata)
        with context.begin_transaction():
            context.run_migrations()
    engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
