from datetime import date, timedelta


def _echeance(**champs):
    donnees = {
        "nom": "Box internet",
        "categorie": "abonnement",
        "date_echeance": (date.today() + timedelta(days=10)).isoformat(),
        "periodicite": "mensuelle",
        "montant": "29.99",
    }
    donnees.update(champs)
    return donnees


def test_sondes(client):
    assert client.get("/health").json() == {"status": "ok"}
    assert client.get("/ready").json() == {"status": "ok"}


def test_metriques(client):
    client.get("/health")
    reponse = client.get("/metrics")
    assert reponse.status_code == 200
    assert "paperasse_http_requests_total" in reponse.text


def test_cycle_complet(client):
    cree = client.post("/api/echeances", json=_echeance())
    assert cree.status_code == 201
    echeance = cree.json()
    assert echeance["rappel_jours_avant"] == 30

    assert client.get(f"/api/echeances/{echeance['id']}").json()["nom"] == "Box internet"

    modifie = client.patch(f"/api/echeances/{echeance['id']}", json={"montant": "24.99"})
    assert modifie.json()["montant"] == "24.99"
    assert modifie.json()["nom"] == "Box internet"

    assert client.delete(f"/api/echeances/{echeance['id']}").status_code == 204
    assert client.get(f"/api/echeances/{echeance['id']}").status_code == 404


def test_liste_triee_et_filtree(client):
    client.post("/api/echeances", json=_echeance(nom="Tard", date_echeance="2030-01-01"))
    client.post(
        "/api/echeances",
        json=_echeance(nom="Tôt", categorie="document", date_echeance="2029-01-01"),
    )
    assert [e["nom"] for e in client.get("/api/echeances").json()] == ["Tôt", "Tard"]
    documents = client.get("/api/echeances", params={"categorie": "document"}).json()
    assert [e["nom"] for e in documents] == ["Tôt"]


def test_validation(client):
    assert client.post("/api/echeances", json=_echeance(nom="")).status_code == 422
    assert client.post("/api/echeances", json=_echeance(montant="-1")).status_code == 422
    assert client.post("/api/echeances", json=_echeance(categorie="inconnue")).status_code == 422


def test_resume(client):
    client.post("/api/echeances", json=_echeance(montant="10.00", periodicite="mensuelle"))
    client.post("/api/echeances", json=_echeance(montant="60.00", periodicite="annuelle"))
    client.post("/api/echeances", json=_echeance(montant="30.00", periodicite="trimestrielle"))
    # Une garantie n'est pas un coût récurrent
    client.post(
        "/api/echeances",
        json=_echeance(
            categorie="garantie",
            montant="500.00",
            periodicite="aucune",
            date_echeance=(date.today() + timedelta(days=200)).isoformat(),
        ),
    )

    resume = client.get("/api/resume").json()
    assert resume["cout_annuel"] == "300.00"  # 120 + 60 + 120
    assert resume["cout_mensuel"] == "25.00"
    assert resume["par_categorie"]["abonnement"] == 3
    assert resume["par_categorie"]["garantie"] == 1
    assert len(resume["prochaines"]) == 3
