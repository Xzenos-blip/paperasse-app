"""Application FastAPI : routes métier, sondes de santé et métriques Prometheus."""

import logging
import time

import uvicorn
from fastapi import FastAPI, Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest
from sqlalchemy import text

from paperasse import __version__
from paperasse.api.routes import router
from paperasse.config import get_settings
from paperasse.db import get_engine
from paperasse.logging_setup import setup_logging

logger = logging.getLogger(__name__)

REQUETES = Counter(
    "paperasse_http_requests_total", "Requêtes HTTP reçues", ["method", "route", "status"]
)
DUREE = Histogram(
    "paperasse_http_request_duration_seconds", "Durée des requêtes HTTP", ["method", "route"]
)

app = FastAPI(title="Paperasse", version=__version__)
app.include_router(router)


@app.middleware("http")
async def mesurer(request: Request, call_next):
    debut = time.perf_counter()
    reponse = await call_next(request)
    # Le modèle de route (/api/echeances/{echeance_id}) évite une métrique par identifiant
    route = request.scope.get("route")
    chemin = route.path if route is not None else "inconnue"
    DUREE.labels(request.method, chemin).observe(time.perf_counter() - debut)
    REQUETES.labels(request.method, chemin, str(reponse.status_code)).inc()
    return reponse


@app.get("/health", tags=["exploitation"])
def health() -> dict[str, str]:
    """Sonde de vie : le processus répond."""
    return {"status": "ok"}


@app.get("/ready", tags=["exploitation"])
def ready(response: Response) -> dict[str, str]:
    """Sonde de disponibilité : la base de données est joignable."""
    try:
        with get_engine().connect() as connexion:
            connexion.execute(text("SELECT 1"))
    except Exception:
        logger.exception("Base de données injoignable")
        response.status_code = 503
        return {"status": "indisponible"}
    return {"status": "ok"}


@app.get("/metrics", include_in_schema=False)
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


def run() -> None:
    settings = get_settings()
    setup_logging(settings.log_level)
    logger.info("Démarrage de l'API", extra={"version": __version__, "port": settings.port})
    # log_config=None : uvicorn utilise nos journaux JSON
    uvicorn.run(app, host=settings.host, port=settings.port, log_config=None, proxy_headers=True)
