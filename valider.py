"""Étape 3 : l'analyste décide. Chaque décision est gardée dans journal.csv, puis un score est calculé.

Usage : python valider.py
Vous donnez votre avis AVANT de voir celui de l'IA, pour ne pas être influencé.
"""
import csv
import json
import os
from datetime import datetime

ORDRE = ["Faible", "Moyenne", "Élevée", "Critique"]
CHAMPS = ["date_decision", "id", "regle", "description", "mitre", "ia_seule", "proposee", "avis_analyste", "decision", "motif"]


def choisir(question, defaut=None):
    while True:
        r = input(question).strip()
        if not r and defaut:
            return defaut
        if r in ("1", "2", "3", "4"):
            return ORDRE[int(r) - 1]
        print("   Tapez 1, 2, 3 ou 4.")


def deja_faits(chemin):
    if not os.path.exists(chemin):
        return set()
    with open(chemin, encoding="utf-8-sig", newline="") as f:
        return {int(l["id"]) for l in csv.DictReader(f, delimiter=";")}


def bilan(chemin):
    with open(chemin, encoding="utf-8-sig", newline="") as f:
        lignes = list(csv.DictReader(f, delimiter=";"))
    n = len(lignes)
    graves = [l for l in lignes if l["avis_analyste"] in ORDRE[2:]]
    texte = [f"{n} alertes validées, dont {len(graves)} graves (Élevée ou Critique) selon l'analyste"]
    for nom, c in (("IA seule", "ia_seule"), ("IA + règle", "proposee")):
        justes = sum(l[c] == l["avis_analyste"] for l in lignes)
        vues = sum(l[c] in ORDRE[2:] for l in graves)
        texte.append(f"{nom} : {justes}/{n} priorités identiques à l'analyste, {vues}/{len(graves)} alertes graves repérées")
    texte.append(f"Décisions différentes de la proposition : {sum(l['decision'] != l['proposee'] for l in lignes)}")
    print("\n" + "\n".join(texte))
    with open("bilan.md", "w", encoding="utf-8") as f:
        f.write("# Bilan du tri\n\n" + "\n".join(f"- {t}" for t in texte) + "\n")


def main():
    tri = json.load(open("tri.json", encoding="utf-8"))
    chemin = "journal.csv"
    faits = deja_faits(chemin)
    nouveau = not os.path.exists(chemin)
    with open(chemin, "a", encoding="utf-8-sig" if nouveau else "utf-8", newline="") as f:
        w = csv.DictWriter(f, CHAMPS, delimiter=";")
        if nouveau:
            w.writeheader()
        for a in tri:
            if a["id"] in faits:
                continue
            print("\n" + "=" * 78)
            print(f"Alerte {a['id']}/{len(tri)}  |  {a['description']}  |  niveau {a['niveau']}/15  |  {a['nb']} fois")
            print(f"MITRE : {', '.join(a['mitre']) or '-'} {', '.join(a['technique'])}")
            print(f"Source : {a['ip'] or '-'}   Fichier : {a['fichier'] or '-'}\nJournal : {a['journal'] or '-'}")
            avis = choisir("\nVotre avis ? 1 Faible, 2 Moyenne, 3 Élevée, 4 Critique : ")
            print(f"\nIA : {a['ia'] or 'illisible'}  |  Proposée après la règle : {a['proposee']}")
            print(f"Explication : {a['explication']}\nÀ vérifier : {' / '.join(a['verifications']) or '-'}")
            if a["consigne_cachee"]:
                print("ATTENTION : ce journal contient peut-être une consigne cachée pour l'IA.")
            decision = choisir(f"Décision finale ? (Entrée = {avis}) : ", avis)
            motif = input("Motif (facultatif) : ").strip()
            w.writerow({"date_decision": datetime.now().isoformat(timespec="seconds"), "id": a["id"], "regle": a["regle"],
                        "description": a["description"], "mitre": " ".join(a["mitre"]), "ia_seule": a["ia"] or "",
                        "proposee": a["proposee"], "avis_analyste": avis, "decision": decision, "motif": motif})
            f.flush()
    bilan(chemin)


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print("\nArrêté. Vos décisions sont gardées : relancez pour continuer.")
