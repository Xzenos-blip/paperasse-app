# Paperasse

Assistant d'échéances pour le foyer : ne plus rater une date importante.

- **Abonnements** : coût total par mois et par an, reconduction automatique de la date.
- **Garanties** : date de fin de garantie.
- **Papiers et entretiens** : contrôle technique, assurance, passeport, chaudière…
- **Rappels automatiques** dans les journaux ou sur téléphone ([ntfy](https://ntfy.sh)) avant chaque échéance.

L'infrastructure, la CI/CD et l'exploitation sont dans
[paperasse-infra](https://github.com/Xzenos-blip/paperasse-infra).

## Composants

| Composant | Emplacement | Commande | Rôle |
|-----------|-------------|----------|------|
| API | `src/paperasse/api/` | `paperasse-api` | API REST (FastAPI), sondes `/health` et `/ready`, métriques `/metrics` |
| Worker | `src/paperasse/worker/` | `paperasse-worker` (`--once` pour un seul cycle) | Reporte les échéances récurrentes et envoie les rappels |
| Migrations | `src/paperasse/migrations/` | `paperasse-migrate` | Crée ou met à jour les tables (Alembic) |
| Frontend | `frontend/` | aucune (fichiers statiques) | Interface web, appelle l'API sur `/api` |
| PostgreSQL | externe | | Données |

L'API et le worker partagent le même code Python : un seul paquet, plusieurs commandes.
La configuration passe uniquement par des variables d'environnement préfixées `PAPERASSE_`
(voir `src/paperasse/config.py`). Les journaux sont écrits en JSON sur la sortie standard.

La documentation de l'API est générée automatiquement sur `/docs` une fois l'API lancée.

## Développement

```bash
python -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"

pytest            # tests (SQLite temporaire, ou PostgreSQL si PAPERASSE_DATABASE_URL est défini)
ruff check .      # lint
ruff format .     # mise en forme
```

Le lancement complet avec PostgreSQL fait l'objet du ticket
[paperasse-infra#9](https://github.com/Xzenos-blip/paperasse-infra/issues/9).
