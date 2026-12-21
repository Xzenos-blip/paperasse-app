# Paperasse

Assistant d'échéances pour le foyer : ne plus rater une date importante.

- **Abonnements** : coût total par mois et par an, date de reconduction, préavis de résiliation.
- **Garanties** : date de fin, facture scannée jointe.
- **Papiers et entretiens** : contrôle technique, assurance, passeport, chaudière…
- **Rappels automatiques** par e-mail ou notification sur téléphone avant chaque échéance.

## Composants

| Composant | Rôle |
|-----------|------|
| `api/` | API REST (Python, FastAPI) |
| `worker/` | Envoi des rappels (tâche planifiée) |
| `frontend/` | Interface web |
| PostgreSQL | Données |
| S3 | Factures et justificatifs |

L'infrastructure, la CI/CD et l'exploitation sont dans
[paperasse-infra](https://github.com/Xzenos-blip/paperasse-infra).

## Démarrage local

À venir : `docker compose up`.
