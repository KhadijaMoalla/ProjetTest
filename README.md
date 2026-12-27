# FitClub — Projet de tests QA (3 couches)

Projet de test autonome conçu pour l'application **FitClub** (`C:\laragon\www\fitclub`),
adapté du modèle `Net_folder_Test - Copie` : mêmes conventions en français
(noms de tests, `pytest.ini`, `config.ini`, `readProperties.py`, `customLogger.py`,
`scenario.py`, `XLUtils.py`, page objects Selenium, captures d'écran par test, preuves).

> **Aucun fichier de l'application FitClub n'a été modifié.** Tous les tests sont
> externes à l'application (HTTP/session, navigateur, ou PHPUnit avec base SQLite
> en mémoire pour la couche unitaire).

---

## 1. Résultats de la dernière exécution

| Couche | Outil | Tests | Assertions | Statut | Rapport |
|---|---|---:|---:|---|---|
| **Unitaires** | PHPUnit 12.5.39 | 116 | 348 | ✅ 116 passed | `Preuves/rapport_unitaires.xml`, `Preuves/logs/unitaires_phpunit.txt` |
| **Api** | pytest 9.1.1 + requests | 130 | — | ✅ 130 passed (104 s) | `Preuves/rapport_api.html`, `Preuves/logs/api_pytest.txt` |
| **Interface** | pytest 9.1.1 + Selenium (Edge 159) | 21 | — | ✅ 21 passed (155 s) | `Preuves/rapport_interface.html`, `Preuves/logs/ui_pytest.txt` |

Preuves complémentaires :
- `Preuves/LoginData_resultats.xlsx` : classeur DDT avec la colonne `resultat` renseignée (`Pass` pour les 5 lignes) ;
- `Preuves/logs/interface_automation.log` : journal horodaté de chaque étape des scénarios Selenium ;
- `Preuves/logs/api_tests.log` : journal des requêtes HTTP de la couche Api ;
- `Interface/tests/screenshots/` : **21 captures d'écran** `*_PASS.png` (une par test d'interface).

---

## 2. Arborescence

```
fitclub-tests/
├── README.md
├── Unitaires/                      # Couche 1 — tests PHPUnit (PHP)
│   ├── phpunit.xml                 # Base SQLite :memory:, namespace FitClubTests\*
│   └── tests/
│       ├── Unit/UserRoleTest.php
│       └── Feature/                # Auth, AccessControl, SpecialtyManagement,
│                                   # SessionPlanning, ReservationFlow,
│                                   # MemberSubscriptionPayment, CoachManagement
├── Api/                            # Couche 2 — tests HTTP (pytest + requests)
│   ├── pytest.ini, requirements.txt
│   ├── Configurations/config.ini   # URL, comptes de démo, accès MySQL (nettoyage)
│   ├── utilities/                  # webClient.py, readProperties.py, customLogger.py, cleanup.php
│   ├── tests/                      # conftest.py + test_01 … test_08
│   └── Logs/api_tests.log
├── Interface/                      # Couche 3 — tests UI (pytest + Selenium)
│   ├── pytest.ini, requirements.txt
│   ├── Configurations/config.ini   # URL, comptes, navigateur, accès technique nettoyage
│   ├── pages/                      # BasePage, LoginPage, DashboardPage, SpecialtiesPage,
│   │                               # MembersPage, ReservationsPage, CoachSeancesPage
│   ├── utilities/                  # readProperties, newCustomLogger, scenario, XLUtils,
│   │                               # preparation.py, generer_donnees.py
│   ├── TestData/LoginData.xlsx     # données DDT (générées par generer_donnees.py)
│   ├── tests/                      # conftest.py + test_001 … test_012 + screenshots/
│   └── Logs/automation.log
└── Preuves/
    ├── rapport_unitaires.xml
    ├── rapport_api.html
    ├── rapport_interface.html
    ├── LoginData_resultats.xlsx
    └── logs/                       # sorties texte et journaux
```

---

## 3. Prérequis et démarrage de l'application testée

1. **MySQL Laragon** (port 3306, base `fitclub`, utilisateur `root` sans mot de passe) :
   ```powershell
   & "C:\laragon\bin\mysql\mysql-8.0.30-winx64\bin\mysqld.exe" `
     --defaults-file="C:\laragon\bin\mysql\mysql-8.0.30-Win32-vs16-x64\my.ini"
   ```
2. **Application FitClub** servie sur `http://127.0.0.1:8000` :
   ```powershell
   Set-Location C:\laragon\www\fitclub
   & "C:\laragon\bin\php\php-8.3.30-nts-Win32-vs16-x64\php.exe" artisan serve --host=127.0.0.1 --port=8000
   ```
   Vérifier : `GET http://127.0.0.1:8000/login` répond 200.
3. **Comptes de démonstration** (seeder FitClub, définis dans `Interface/Configurations/config.ini` et `Api/Configurations/config.ini`) :
   - admin : `admin@fitclub.test` / `Admin12345*`
   - coach : `coach@fitclub.test` / `Coach12345*`
   - adhérent : `membre@fitclub.test` / `Membre12345*`
4. **Python 3.13** et dépendances (déjà installées) :
   ```powershell
   & "C:\Users\MSI\AppData\Local\Programs\Python\Python313\python.exe" -m pip install -r Api\requirements.txt
   & "C:\Users\MSI\AppData\Local\Programs\Python\Python313\python.exe" -m pip install -r Interface\requirements.txt
   ```
   (dans l'environnement de la machine, `python` seul n'est pas fiable : utiliser le chemin complet ci-dessus).
5. **Navigateur + driver** : Selenium Manager télécharge automatiquement `msedgedriver`
   (Edge 159) ou `chromedriver` ; les drivers sont mis en cache dans `C:\Users\MSI\.cache\selenium`.

---

## 4. Couche Unitaires (PHPUnit)

Tests isolés de l'application (règles de rôles, contrôle d'accès, validation et CRUD
des spécialités, adhérents/coachs, séances/plannings, réservations, abonnements/paiements).
Ils utilisent `RefreshDatabase` sur une base **SQLite en mémoire** (aucune donnée MySQL
n'est touchée) et `Mail::fake()` pour ne pas envoyer d'e-mails réels.

```powershell
Set-Location C:\laragon\www\fitclub
$php = "C:\laragon\bin\php\php-8.3.30-nts-Win32-vs16-x64\php.exe"
& $php -d extension_dir="C:\laragon\bin\php\php-8.3.30-nts-Win32-vs16-x64\ext" `
  -d extension=pdo_sqlite -d extension=sqlite3 `
  vendor/bin/phpunit -c "C:/laragon/www/fitclub-tests/Unitaires/phpunit.xml" `
  --testdox-text "C:/laragon/www/fitclub-tests/Preuves/logs/unitaires_phpunit.txt" `
  --log-junit "C:/laragon/www/fitclub-tests/Preuves/rapport_unitaires.xml"
```

> Les options `-d extension=pdo_sqlite -d extension=sqlite3` sont nécessaires car le
> `php.ini` Laragon n'active pas SQLite. Le `php` par défaut du PATH (XAMPP 8.2) échoue
> au contrôle de plateforme de FitClub : utiliser PHP 8.3 de Laragon.

Résultat attendu : `OK (116 tests, 348 assertions)`.

---

## 5. Couche Api (pytest + requests)

FitClub n'expose pas d'API REST : les tests pilotent les **routes web Laravel à sessions**.
Le client `utilities/webClient.py` gère les cookies, le **CSRF** (`XSRF-TOKEN` +
en-tête `X-XSRF-TOKEN`), le spoofing `_method` et l'analyse des flashs/erreurs HTML.

```powershell
Set-Location C:\laragon\www\fitclub-tests\Api
$py = "C:\Users\MSI\AppData\Local\Programs\Python\Python313\python.exe"
& $py -m pytest -q --html="C:\laragon\www\fitclub-tests\Preuves\rapport_api.html" --self-contained-html
```

Options utiles : `-m securite`, `-m valeurs_limites`, `-m partitions`, `-m performance`,
`-m ddt`, `-m regression`, `-k <mot-clé>`.

Contenu (130 tests) :
- `test_01_auth` : inscription, connexion, déconnexion, rôles du tableau de bord, erreurs inline, limites de mot de passe (7/8) ;
- `test_02_securite` : redirections invité, CSRF 419, matrice 403 par rôle, échappement XSS ;
- `test_03_specialties` : CRUD + validations + valeurs limites 1/255/256 + 404 ;
- `test_04_membres_coachs` : CRUD adhérent/coach, validations, e-mail en doublon, 404 ;
- `test_05_seances_plannings` : CRUD séances/plannings, limites capacité/durée/heures, cloisonnement coach ;
- `test_06_reservations_membres` : créneaux futurs, doublon, séance complète (capacité 1), annulation et libération de place, séance passée, 403 inter-adhérents ;
- `test_07_abonnements_paiements` : formules, souscription, paiement, facture `PAY-xxxx`, méthode invalide, montant négatif/0, cloisonnement ;
- `test_08_performance` : seuils de temps de réponse (< 2 s par page, moyenne < 1,5 s sur 5 requêtes répétées).

---

## 6. Couche Interface (pytest + Selenium)

Page objects dans `Interface/pages/`, attentes explicites, journalisation par étapes
(`Scenario`) et capture d'écran automatique par test (`Interface/tests/screenshots`).

```powershell
Set-Location C:\laragon\www\fitclub-tests\Interface
$py = "C:\Users\MSI\AppData\Local\Programs\Python\Python313\python.exe"
& $py -m pytest -q --html="C:\laragon\www\fitclub-tests\Preuves\rapport_interface.html" --self-contained-html
```

Options : `--browser chrome|edge` (défaut `edge`), `--headless`, `--pause N` (secondes
d'attente en fin de test pour observer), `--lent N` (ralentit chaque action Selenium).
Marqueurs : `securite`, `partitions`, `valeurs_limites`, `ddt`, `regression`.

Contenu (21 tests) :
- `test_001_login_page` : titre, champs requis, lien d'inscription, e-mail invalide bloqué par HTML5 ;
- `test_002_login` : connexion admin, badge « Espace administration », menu admin ;
- `test_003_logout` : modale de déconnexion, retour accueil, session invalidée ;
- `test_004_login_invalide` : mauvais mot de passe et e-mail inconnu (« Identifiants invalides. ») ;
- `test_005_validation_html5` : formulaire vide bloqué par le navigateur ;
- `test_006_login_ddt` : **DDT Excel** `TestData/LoginData.xlsx` (3 profils valides + 2 échecs), écrit `Pass`/`Fail` dans la colonne `resultat` ;
- `test_007_redirection` : route protégée → `/login` → retour sur la route demandée après connexion ;
- `test_008_specialites_crud` : création, modification, suppression (confirm JS) d'une spécialité avec vérification des flashs ;
- `test_009_specialites_limites` : nom en espaces refusé, 256 caractères refusé, 255 caractères accepté puis supprimé ;
- `test_010_roles_adherent` : menu et pages de l'adhérent, formulaire d'abonnement, planning, réservation ; 5 URL admin/coach en accès direct → page 403 « Accès non autorisé. » ;
- `test_011_espace_coach` : menu/planning du coach, 403 sur `/admin/members`, création puis suppression d'une séance par le coach ;
- `test_012_reservations_adherent` : un créneau QA est créé par la session admin HTTP, l'adhérent le réserve dans l'interface (flash, badge « Réservé », « Mes réservations ») puis l'annule (confirmation JS, place libérée).

Régénérer le classeur DDT :
```powershell
& "C:\Users\MSI\AppData\Local\Programs\Python\Python313\python.exe" Interface\utilities\generer_donnees.py
```

---

## 7. Jeux de test et nettoyage

Les tests qui créent des données utilisent des préfixes dédiés :
- comptes : `qa.api.<suffixe>@fitclub.test` / `Passe1234` ;
- séances : `QA-…`, plannings : salle `QA-…`, spécialités/formules : `QA-…`.

`Api/utilities/cleanup.php` (appelé automatiquement au début et à la fin de chaque
campagne Api et Interface via PDO MySQL) supprime ces données : e-mails vers les
destinataires `qa.*@fitclub.test` / `qa.*@test.local`, comptes `qa.*@fitclub.test`
(la suppression en cascade nettoie profils, souscriptions, paiements, séances,
plannings et réservations liés), séances `QA-%`, formules et spécialités `QA-%`
(nom ou description), et adhérents orphelins créés par le test CRUD.

Après la dernière campagne, contrôle effectué : **0** donnée `QA-` restante en base.

---

## 8. Remarques techniques

- La locale de l'application est `APP_LOCALE=en` : les messages de validation Laravel
  standards sont en anglais (`The nom field is required.`), tandis que les messages
  métier/flash sont en français ; les tests vérifient le libellé réellement affiché.
- Le layout invité (`/login`, `/register`) n'affiche pas les flashs : les erreurs y sont
  lues dans `.invalid-feedback`.
- Les pages authentifiées affichent les flashs dans `.alert-success` / `.alert-danger`.
- `BasePage` attend la disparition de l'ancienne page (`attendre_staleness`) avant de lire
  un nouveau flash, pour éviter les lectures de message obsolète après un POST/redirect.
- Le titre des onglets utilise un tiret cadratin : `Connexion — FitClub`.
- Les tests de performance sont des seuils indicatifs pour un environnement local
  (`php artisan serve` mono-processus) : ils visent surtout à détecter les régressions
  majeures.
