"""Génère le classeur Excel de données de test (DDT) : TestData/LoginData.xlsx.

Colonnes : email | password | profil_attendu | resultat_attendu | resultat (écrit par le test)
"""
import os

from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill

DOSSIER = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "TestData"))
FICHIER = os.path.join(DOSSIER, "LoginData.xlsx")

LIGNES = [
    ("admin@fitclub.test", "Admin12345*", "Espace administration", "succes"),
    ("coach@fitclub.test", "Coach12345*", "Espace coach", "succes"),
    ("membre@fitclub.test", "Membre12345*", "Espace adhérent", "succes"),
    ("admin@fitclub.test", "Mauvais12345*", "", "echec"),
    ("inconnu@fitclub.test", "Admin12345*", "", "echec"),
]


def generer():
    os.makedirs(DOSSIER, exist_ok=True)
    wb = Workbook()
    ws = wb.active
    ws.title = "login"
    entetes = ["email", "password", "profil_attendu", "resultat_attendu", "resultat"]
    ws.append(entetes)
    for cellule in ws[1]:
        cellule.font = Font(bold=True, color="FFFFFF")
        cellule.fill = PatternFill("solid", fgColor="4E73DF")
    for ligne in LIGNES:
        ws.append(ligne)
    for col, largeur in zip("ABCDE", (30, 20, 28, 18, 14)):
        ws.column_dimensions[col].width = largeur
    wb.save(FICHIER)
    print("Fichier généré :", FICHIER)


if __name__ == "__main__":
    generer()
