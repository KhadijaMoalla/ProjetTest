"""Client HTTP de l'application FitClub (équivalent d'un Page Object pour les tests d'API).

FitClub est une application Laravel à sessions (pas d'API REST) :
- les cookies de session sont conservés dans une `requests.Session` ;
- chaque écriture (POST/PUT/DELETE) est protégée par CSRF : on réutilise le cookie
  `XSRF-TOKEN` fourni par Laravel et on l'envoie dans l'en-tête `X-XSRF-TOKEN`
  (même mécanisme que le client Axios de Laravel) ;
- les formulaires HTML `@method('PUT'|'DELETE')` sont simulés par `_method`.
"""
import html as html_mod
import re
import uuid
from urllib.parse import unquote

import requests

ALERT_RE = re.compile(
    r'<div class="alert alert-(success|danger|info)[^"]*"[^>]*>(.*?)</div>', re.S)
FEEDBACK_RE = re.compile(r'<div class="invalid-feedback">(.*?)</div>', re.S)


def suffixe(n=8):
    """Suffixe unique : la base MySQL est persistante, les noms doivent être uniques."""
    return uuid.uuid4().hex[:n]


def texte_brut(fragment):
    """Supprime les balises HTML et normalise les espaces."""
    texte = re.sub(r"<[^>]+>", " ", fragment)
    texte = html_mod.unescape(texte)
    return re.sub(r"\s+", " ", texte).strip()


def analyser_alertes(page):
    """Messages flash d'une page authentifiée : {'succes', 'erreurs', 'infos'}."""
    resultat = {"succes": None, "erreurs": [], "infos": None}
    for categorie, contenu in ALERT_RE.findall(page):
        contenu = re.sub(r"<button.*?</button>", " ", contenu, flags=re.S)
        if categorie == "danger":
            elements = re.findall(r"<li>(.*?)</li>", contenu, re.S)
            if elements:
                resultat["erreurs"].extend(texte_brut(e) for e in elements)
            else:
                resultat["erreurs"].append(texte_brut(contenu))
        elif categorie == "success":
            resultat["succes"] = texte_brut(contenu)
        elif categorie == "info":
            resultat["infos"] = texte_brut(contenu)
    return resultat


def analyser_erreurs_inline(page):
    """Messages de validation affichés en ligne (pages invité : login, register)."""
    return [texte_brut(m) for m in FEEDBACK_RE.findall(page)]


def trouver_id(page, marqueur, chemin_action):
    """Retrouve l'identifiant d'une ligne de tableau contenant `marqueur`."""
    for ligne in re.findall(r"<tr[^>]*>(.*?)</tr>", page, re.S):
        if marqueur in ligne:
            m = re.search(re.escape(chemin_action) + r"/(\d+)/edit", ligne)
            if m:
                return int(m.group(1))
            m = re.search(re.escape(chemin_action) + r"/(\d+)", ligne)
            if m:
                return int(m.group(1))
    return None


class WebClient:
    def __init__(self, base_url, timeout=30, logger=None):
        self.base_url = base_url.rstrip("/")
        self.timeout = timeout
        self.session = requests.Session()
        self.session.headers.update({"Accept-Language": "fr-FR,fr;q=0.9"})
        self.logger = logger

    # ------------------------------------------------------------------ interne
    def _url(self, chemin):
        if chemin.startswith("http://") or chemin.startswith("https://"):
            return chemin
        return self.base_url + "/" + chemin.lstrip("/")

    def _log(self, methode, chemin, reponse):
        if self.logger:
            self.logger.info("%s %s -> %s", methode, chemin, reponse.status_code)

    def _en_tetes_csrf(self):
        xsrf = self.session.cookies.get("XSRF-TOKEN")
        if not xsrf:
            self.session.get(self._url("/login"), timeout=self.timeout, allow_redirects=False)
            xsrf = self.session.cookies.get("XSRF-TOKEN")
        assert xsrf, "Cookie XSRF-TOKEN introuvable : session Laravel non initialisée"
        return {"X-XSRF-TOKEN": unquote(xsrf)}

    # ------------------------------------------------------------------ verbes
    def get(self, chemin, follow=False, **kw):
        r = self.session.get(self._url(chemin), timeout=self.timeout,
                             allow_redirects=follow, **kw)
        self._log("GET", chemin, r)
        return r

    def _envoyer(self, methode, chemin, data=None, token=True, **kw):
        donnees = dict(data or {})
        entetes = dict(kw.pop("headers", {}))
        if token:
            entetes.update(self._en_tetes_csrf())
        if methode in ("PUT", "DELETE"):
            donnees["_method"] = methode
        r = self.session.post(self._url(chemin), data=donnees, headers=entetes,
                              timeout=self.timeout, allow_redirects=False, **kw)
        self._log(methode, chemin, r)
        return r

    def post(self, chemin, data=None, token=True, **kw):
        return self._envoyer("POST", chemin, data, token, **kw)

    def put(self, chemin, data=None, token=True, **kw):
        return self._envoyer("PUT", chemin, data, token, **kw)

    def delete(self, chemin, data=None, token=True, **kw):
        return self._envoyer("DELETE", chemin, data, token, **kw)

    # ------------------------------------------------------------------ aide
    def suivre(self, reponse):
        """Suit la redirection 302 d'une réponse et retourne la page finale."""
        location = reponse.headers.get("Location")
        assert location, f"Réponse {reponse.status_code} sans en-tête Location"
        r = self.session.get(self._url(location), timeout=self.timeout)
        self._log("GET(suite)", location, r)
        return r

    def authentifier(self, email, mot_de_passe):
        """Charge /login (session + CSRF) puis POST /login ; retourne la réponse brute."""
        self.get("/login")
        return self.post("/login", {"email": email, "password": mot_de_passe})

    def deconnexion(self):
        return self.post("/logout")

    def inscrire(self, nom, email, mot_de_passe, confirmation=None):
        """Charge /register puis POST /register ; retourne la réponse brute."""
        self.get("/register")
        return self.post("/register", {
            "name": nom,
            "email": email,
            "password": mot_de_passe,
            "password_confirmation": confirmation if confirmation is not None else mot_de_passe,
        })
