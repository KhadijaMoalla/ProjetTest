"""Préparation des données QA pour les tests d'interface (via les routes HTTP de l'admin).

Sert uniquement de décor : créer un créneau (séance + planning) que l'adhérent
réservera ensuite dans l'interface Selenium, puis nettoyer après le test.
"""
import os
import re
import subprocess
from urllib.parse import unquote

import requests

from utilities.readProperties import ReadConfig


def nettoyer_donnees_qa():
    """Supprime les données de test préfixées QA- (script PHP partagé avec la couche Api)."""
    script = os.path.normpath(os.path.join(os.path.dirname(__file__), "..", "..",
                                           "Api", "utilities", "cleanup.php"))
    if not os.path.exists(script):
        return
    subprocess.run(
        [ReadConfig.getPhpPath(), script, ReadConfig.getDbHost(), ReadConfig.getDbName(),
         ReadConfig.getDbUser(), ReadConfig.getDbPassword()],
        capture_output=True, text=True, timeout=60)


class AdminApi:
    """Session HTTP administrateur minimale (CSRF Laravel via en-tête X-XSRF-TOKEN)."""

    def __init__(self, base_url=None):
        self.base_url = (base_url or ReadConfig.getApplicationURL()).rstrip("/")
        self.session = requests.Session()
        self.timeout = 30

    def _headers_csrf(self):
        xsrf = self.session.cookies.get("XSRF-TOKEN")
        if not xsrf:
            self.session.get(self.base_url + "/login", timeout=self.timeout)
            xsrf = self.session.cookies.get("XSRF-TOKEN")
        assert xsrf, "Cookie XSRF-TOKEN introuvable"
        return {"X-XSRF-TOKEN": unquote(xsrf)}

    def get(self, chemin, **kw):
        return self.session.get(self.base_url + chemin, timeout=self.timeout, **kw)

    def post(self, chemin, data=None):
        return self.session.post(self.base_url + chemin, data=data or {},
                                 headers=self._headers_csrf(), timeout=self.timeout,
                                 allow_redirects=False)

    def delete(self, chemin):
        return self.session.post(self.base_url + chemin,
                                 data={"_method": "DELETE"},
                                 headers=self._headers_csrf(), timeout=self.timeout,
                                 allow_redirects=False)

    def connecter_admin(self):
        self.get("/login")
        r = self.session.post(self.base_url + "/login",
                              data={"email": ReadConfig.getAdminEmail(),
                                    "password": ReadConfig.getAdminPassword()},
                              headers=self._headers_csrf(), timeout=self.timeout,
                              allow_redirects=False)
        assert r.status_code == 302 and r.headers["Location"].endswith("/dashboard"), \
            f"Connexion admin impossible : {r.status_code}"
        return self

    def _trouver_id(self, chemin, marqueur, action, pages=6):
        for page in range(1, pages + 1):
            html = self.get(chemin, params={"page": page}).text
            for ligne in re.findall(r"<tr[^>]*>(.*?)</tr>", html, re.S):
                if marqueur in ligne:
                    m = re.search(re.escape(action) + r"/(\d+)/edit", ligne)
                    if m:
                        return int(m.group(1))
        return None

    def id_coach_demo(self):
        identifiant = self._trouver_id("/admin/coaches", "coach@fitclub.test", "/admin/coaches")
        assert identifiant, "Coach de démonstration introuvable"
        return identifiant

    def creer_creneau_qa(self, titre, salle, date_seance, debut="18:00", fin="19:00",
                         capacite=10, duree=60):
        r = self.post("/admin/sessions", {
            "coach_id": self.id_coach_demo(),
            "titre": titre,
            "type": "collectif",
            "description": "Créneau QA pour test interface",
            "capacite": capacite,
            "duree_minutes": duree,
        })
        assert r.status_code == 302, f"Création séance QA impossible : {r.status_code}"
        session_id = self._trouver_id("/admin/sessions", titre, "/admin/sessions", pages=3)
        assert session_id, f"Séance {titre} introuvable"

        r = self.post("/admin/plannings", {
            "session_id": session_id,
            "date_seance": date_seance,
            "heure_debut": debut,
            "heure_fin": fin,
            "salle": salle,
        })
        assert r.status_code == 302, f"Création planning QA impossible : {r.status_code}"
        return {"session_id": session_id, "titre": titre, "salle": salle}

    def supprimer_seance(self, session_id):
        r = self.delete(f"/admin/sessions/{session_id}")
        assert r.status_code == 302, f"Suppression séance {session_id} impossible : {r.status_code}"
