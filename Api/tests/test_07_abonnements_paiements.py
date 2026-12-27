"""Niveau API — Abonnements et paiements des adhérents (+ formules côté admin).

Techniques : partitions d'équivalence (méthode de paiement valide / invalide),
valeurs limites sur le montant (0 accepté, négatif refusé) et règles d'accès
(facture d'un autre adhérent interdite, abonnement d'un autre refusé).
"""
import re
from datetime import date

import pytest

from tests.conftest import trouver_id_pagine
from utilities.webClient import analyser_alertes, suffixe

AUJOURDHUI = date.today().isoformat()


def souscrire(adherent):
    """Souscrit à la première formule affichée ; retourne (subscription_id, ms_id, reponse)."""
    page = adherent.get("/mon-espace/abonnements").text
    m = re.search(r"/mon-espace/abonnements/(\d+)/souscrire", page)
    assert m, "Aucune formule à souscrire sur la page abonnements"
    subscription_id = int(m.group(1))
    r = adherent.post(f"/mon-espace/abonnements/{subscription_id}/souscrire")
    assert r.status_code == 302, f"Souscription impossible : {r.status_code}"
    location = r.headers["Location"]
    m2 = re.search(r"abonnement=(\d+)", location)
    assert m2, f"Redirection vers le paiement attendue avec l'abonnement : {location}"
    return subscription_id, int(m2.group(1)), r


def payer(adherent, ms_id, montant="49.90", methode="carte", date_paiement=AUJOURDHUI):
    return adherent.post("/mon-espace/paiements", {
        "member_subscription_id": ms_id,
        "montant": montant,
        "date_paiement": date_paiement,
        "methode": methode,
    })


@pytest.mark.partitions
class TestAbonnementsPaiementsAdherent:

    def test_page_abonnements_affiche_les_formules(self, membre):
        r = membre.get("/mon-espace/abonnements")
        assert r.status_code == 200
        assert "Mes abonnements" in r.text
        assert "DT" in r.text
        assert "/souscrire" in r.text

    def test_souscrire_puis_payer_et_consulter_la_facture(self, creer_membre):
        adherent = creer_membre("QA Payeur")
        _, ms_id, r = souscrire(adherent)
        assert r.headers["Location"].endswith(f"/mon-espace/paiements/nouveau?abonnement={ms_id}")

        page = adherent.suivre(r)
        assert page.status_code == 200
        assert "Nouveau paiement" in page.text
        succes = analyser_alertes(page.text)["succes"]
        assert succes and "souscrit" in succes.lower()

        r = payer(adherent, ms_id, montant="49.90", methode="carte")
        assert r.status_code == 302
        m = re.search(r"/mon-espace/paiements/(\d+)/facture", r.headers["Location"])
        assert m, f"Redirection facture attendue : {r.headers['Location']}"
        payment_id = int(m.group(1))

        facture = adherent.suivre(r)
        assert facture.status_code == 200
        assert analyser_alertes(facture.text)["succes"] == "Paiement enregistré. Voici votre facture."
        assert "Facture" in facture.text
        m_ref = re.search(r"PAY-\d+", facture.text)
        assert m_ref, "La facture doit contenir une référence PAY-xxxx"
        reference = m_ref.group(0)
        assert "49,90" in facture.text
        assert "carte" in facture.text
        assert "paye" in facture.text

        # Historique des paiements
        historique = adherent.get("/mon-espace/paiements")
        assert historique.status_code == 200
        assert reference in historique.text
        assert f"/mon-espace/paiements/{payment_id}/facture" in historique.text

    def test_paiement_refuse_une_methode_inconnue(self, creer_membre):
        adherent = creer_membre("QA Methode")
        _, ms_id, _ = souscrire(adherent)
        adherent.get(f"/mon-espace/paiements/nouveau?abonnement={ms_id}")
        r = payer(adherent, ms_id, methode="bitcoin")
        assert r.status_code == 302
        page = adherent.suivre(r)
        erreurs = " ".join(analyser_alertes(page.text)["erreurs"]).lower()
        assert "methode" in erreurs or "method" in erreurs
        assert "PAY-" not in adherent.get("/mon-espace/paiements").text

    def test_paiement_refuse_un_montant_negatif(self, creer_membre):
        adherent = creer_membre("QA Negatif")
        _, ms_id, _ = souscrire(adherent)
        adherent.get(f"/mon-espace/paiements/nouveau?abonnement={ms_id}")
        r = payer(adherent, ms_id, montant="-0.01")
        assert r.status_code == 302
        page = adherent.suivre(r)
        erreurs = " ".join(analyser_alertes(page.text)["erreurs"]).lower()
        assert "montant" in erreurs

    @pytest.mark.valeurs_limites
    def test_paiement_montant_zero_accepte(self, creer_membre):
        adherent = creer_membre("QA Zero")
        _, ms_id, _ = souscrire(adherent)
        r = payer(adherent, ms_id, montant="0")
        assert r.status_code == 302
        assert "/facture" in r.headers["Location"]
        facture = adherent.suivre(r)
        assert "0,00" in facture.text

    def test_paiement_abonnement_d_un_autre_membre_refuse(self, creer_membre):
        membre_a = creer_membre("QA Membre A")
        membre_b = creer_membre("QA Membre B")
        _, ms_id_a, _ = souscrire(membre_a)
        souscrire(membre_b)

        r = payer(membre_b, ms_id_a)
        assert r.status_code == 404
        # Aucun paiement visible côté B
        assert "PAY-" not in membre_b.get("/mon-espace/paiements").text

    def test_facture_d_un_autre_membre_interdite(self, creer_membre):
        membre_a = creer_membre("QA Facture A")
        membre_b = creer_membre("QA Facture B")
        _, ms_id_a, _ = souscrire(membre_a)
        r = payer(membre_a, ms_id_a)
        m = re.search(r"/mon-espace/paiements/(\d+)/facture", r.headers["Location"])
        assert m
        assert membre_b.get(f"/mon-espace/paiements/{m.group(1)}/facture").status_code == 403

    def test_planning_personnel_du_membre_accessible(self, membre):
        r = membre.get("/mon-espace/planning")
        assert r.status_code == 200
        assert "Mon planning" in r.text


@pytest.mark.partitions
class TestFormulesAdmin:

    def test_cycle_creation_modification_suppression_formule(self, admin):
        s = suffixe()
        nom = f"QA-Formule-{s}"
        admin.get("/admin/subscriptions/create")
        r = admin.post("/admin/subscriptions", {
            "nom": nom,
            "description": "Formule de test QA",
            "duree_mois": 2,
            "prix": 75.50,
        })
        assert r.status_code == 302
        assert r.headers["Location"].endswith("/admin/subscriptions")
        page = admin.suivre(r)
        assert analyser_alertes(page.text)["succes"] == "Formule créée avec succès."
        assert nom in page.text

        identifiant = trouver_id_pagine(admin, "/admin/subscriptions", nom, "/admin/subscriptions", 3)
        assert identifiant

        nouveau_nom = f"QA-Formule-Mod-{s}"
        r = admin.put(f"/admin/subscriptions/{identifiant}", {
            "nom": nouveau_nom,
            "description": "Formule modifiée",
            "duree_mois": 3,
            "prix": 99.90,
        })
        assert r.status_code == 302
        page = admin.suivre(r)
        assert analyser_alertes(page.text)["succes"] == "Formule mise à jour."
        assert nouveau_nom in page.text

        r = admin.delete(f"/admin/subscriptions/{identifiant}")
        assert r.status_code == 302
        page = admin.suivre(r)
        assert analyser_alertes(page.text)["succes"] == "Formule supprimée."
        assert nouveau_nom not in page.text

    def test_formule_refuse_duree_nulle_et_prix_negatif(self, admin):
        s = suffixe()
        nom = f"QA-Formule-Invalide-{s}"
        admin.get("/admin/subscriptions/create")
        r = admin.post("/admin/subscriptions", {
            "nom": nom,
            "duree_mois": 0,
            "prix": -1,
        })
        assert r.status_code == 302
        assert r.headers["Location"].endswith("/admin/subscriptions/create")
        page = admin.suivre(r)
        erreurs = " ".join(analyser_alertes(page.text)["erreurs"]).lower()
        assert "duree" in erreurs
        assert "prix" in erreurs
        assert trouver_id_pagine(admin, "/admin/subscriptions", nom, "/admin/subscriptions", 2) is None

    def test_formule_prix_zero_accepte(self, admin):
        s = suffixe()
        nom = f"QA-Formule-Gratuite-{s}"
        r = admin.post("/admin/subscriptions", {
            "nom": nom,
            "description": "Essai gratuit",
            "duree_mois": 1,
            "prix": 0,
        })
        assert r.status_code == 302
        identifiant = trouver_id_pagine(admin, "/admin/subscriptions", nom, "/admin/subscriptions", 3)
        assert identifiant
        admin.delete(f"/admin/subscriptions/{identifiant}")
