// Interface Paperasse : appelle l'API sur /api (servie derrière le même reverse proxy).
const API = "/api";

const formulaire = document.getElementById("formulaire");
const liste = document.getElementById("liste");
const filtre = document.getElementById("filtre");
const erreur = document.getElementById("erreur");
const annuler = document.getElementById("annuler");
const titreFormulaire = document.getElementById("titre-formulaire");

const euros = new Intl.NumberFormat("fr-FR", { style: "currency", currency: "EUR" });
const dateFr = new Intl.DateTimeFormat("fr-FR");

async function appeler(chemin, options = {}) {
  const reponse = await fetch(API + chemin, {
    headers: { "Content-Type": "application/json" },
    ...options,
  });
  if (!reponse.ok) {
    const detail = await reponse.json().catch(() => ({}));
    throw new Error(typeof detail.detail === "string" ? detail.detail : `Erreur ${reponse.status}`);
  }
  return reponse.status === 204 ? null : reponse.json();
}

function joursRestants(dateIso) {
  const aujourdHui = new Date();
  aujourdHui.setHours(0, 0, 0, 0);
  return Math.round((new Date(dateIso + "T00:00:00") - aujourdHui) / 86400000);
}

function cellule(texte, classe) {
  const td = document.createElement("td");
  td.textContent = texte;
  if (classe) td.className = classe;
  return td;
}

function bouton(texte, action) {
  const b = document.createElement("button");
  b.type = "button";
  b.textContent = texte;
  b.addEventListener("click", action);
  return b;
}

function afficherListe(echeances) {
  liste.replaceChildren();
  for (const e of echeances) {
    const jours = joursRestants(e.date_echeance);
    const tr = document.createElement("tr");
    tr.append(
      cellule(e.nom),
      cellule(e.categorie),
      cellule(dateFr.format(new Date(e.date_echeance + "T00:00:00"))),
      cellule(jours < 0 ? "passée" : `${jours} j`, jours <= 7 ? "urgent" : jours <= 30 ? "bientot" : ""),
      cellule(e.montant === null ? "" : euros.format(Number(e.montant))),
    );
    const actions = document.createElement("td");
    actions.className = "boutons";
    actions.append(bouton("Modifier", () => editer(e)), bouton("Supprimer", () => supprimer(e)));
    tr.append(actions);
    liste.append(tr);
  }
}

async function rafraichir() {
  try {
    const parametre = filtre.value ? `?categorie=${encodeURIComponent(filtre.value)}` : "";
    const [echeances, resume] = await Promise.all([
      appeler(`/echeances${parametre}`),
      appeler("/resume"),
    ]);
    afficherListe(echeances);
    document.getElementById("cout-mensuel").textContent = euros.format(Number(resume.cout_mensuel));
    document.getElementById("cout-annuel").textContent = euros.format(Number(resume.cout_annuel));
    document.getElementById("nb-prochaines").textContent = resume.prochaines.length;
  } catch (e) {
    montrerErreur(e);
  }
}

function montrerErreur(e) {
  erreur.textContent = e.message;
  erreur.hidden = false;
}

function reinitialiser() {
  formulaire.reset();
  formulaire.elements.id.value = "";
  titreFormulaire.textContent = "Ajouter une échéance";
  annuler.hidden = true;
}

function editer(e) {
  for (const champ of ["nom", "categorie", "date_echeance", "periodicite", "rappel_jours_avant"]) {
    formulaire.elements[champ].value = e[champ];
  }
  formulaire.elements.montant.value = e.montant ?? "";
  formulaire.elements.notes.value = e.notes ?? "";
  formulaire.elements.id.value = e.id;
  titreFormulaire.textContent = `Modifier « ${e.nom} »`;
  annuler.hidden = false;
  formulaire.scrollIntoView({ behavior: "smooth" });
}

async function supprimer(e) {
  if (!confirm(`Supprimer « ${e.nom} » ?`)) return;
  try {
    await appeler(`/echeances/${e.id}`, { method: "DELETE" });
    await rafraichir();
  } catch (err) {
    montrerErreur(err);
  }
}

formulaire.addEventListener("submit", async (evenement) => {
  evenement.preventDefault();
  erreur.hidden = true;
  const f = formulaire.elements;
  const donnees = {
    nom: f.nom.value.trim(),
    categorie: f.categorie.value,
    date_echeance: f.date_echeance.value,
    periodicite: f.periodicite.value,
    montant: f.montant.value === "" ? null : f.montant.value,
    rappel_jours_avant: Number(f.rappel_jours_avant.value || 0),
    notes: f.notes.value.trim() || null,
  };
  try {
    if (f.id.value) {
      await appeler(`/echeances/${f.id.value}`, { method: "PATCH", body: JSON.stringify(donnees) });
    } else {
      await appeler("/echeances", { method: "POST", body: JSON.stringify(donnees) });
    }
    reinitialiser();
    await rafraichir();
  } catch (err) {
    montrerErreur(err);
  }
});

annuler.addEventListener("click", reinitialiser);
filtre.addEventListener("change", rafraichir);
rafraichir();
