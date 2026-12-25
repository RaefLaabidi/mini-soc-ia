"""Étape 4 : prépare le rapport d'incident. Les faits sont remplis, l'analyse est à écrire par vous.

Usage : python rapport.py        (après valider.py)
Crée rapport_incident.md. Refuse d'écraser un rapport déjà commencé.
"""
import csv
import json
import os
import sys

ORDRE = ["Faible", "Moyenne", "Élevée", "Critique"]
SORTIE = "rapport_incident.md"


def main():
    if os.path.exists(SORTIE):
        sys.exit(f"{SORTIE} existe déjà. Renommez-le pour en créer un nouveau.")
    alertes = {str(a["id"]): a for a in json.load(open("tri.json", encoding="utf-8"))}
    with open("journal.csv", encoding="utf-8-sig", newline="") as f:
        decisions = [l for l in csv.DictReader(f, delimiter=";") if l["id"] in alertes]
    graves = [l for l in decisions if l["decision"] in ORDRE[2:]]
    if not graves:
        sys.exit("Aucune alerte Élevée ou Critique dans journal.csv : pas d'incident à raconter.")
    graves.sort(key=lambda l: alertes[l["id"]]["date"])
    faits = [alertes[l["id"]] for l in graves]
    pire = max((l["decision"] for l in graves), key=ORDRE.index)
    propre = lambda t: str(t).replace("|", "/").replace("\n", " ").replace("<", "(").replace(">", ")")

    lignes = ["# Rapport d'incident", "",
              "> Incident simulé sur ma propre machine de test.", "",
              f"- **Machines** : {', '.join(sorted({a['machine'] or '-' for a in faits}))}",
              f"- **Début** : {faits[0]['date'][:19].replace('T', ' ')}",
              f"- **Dernière alerte** : {faits[-1]['date'][:19].replace('T', ' ')}",
              f"- **Gravité retenue** : {pire}",
              f"- **Techniques MITRE ATT&CK** : {', '.join(sorted({m for a in faits for m in a['mitre']})) or '-'}", "",
              "## 1. Résumé", "", "À ÉCRIRE : 3 phrases pour un directeur. Que s'est-il passé ? Est-ce fini ? Que faut-il faire ?", "",
              "## 2. Chronologie", "", "| Heure | Règle | Alerte | Fois | Décision | Détail |", "|---|---|---|---|---|---|"]
    for l, a in zip(graves, faits):
        lignes.append(f"| {a['date'][11:19]} | {a['regle']} | {propre(a['description'])} | {a['nb']} | {l['decision']} | {propre(a['journal'])[:120]} |")
    lignes += ["", "## 3. Analyse", "", "À ÉCRIRE : l'attaque a-t-elle réussi ? Quelle preuve ? Qu'est-ce que je ne sais pas ?", "",
               "## 4. Plan d'action", "", "| Priorité | Action | Qui |", "|---|---|---|",
               "| Tout de suite | À ÉCRIRE | |", "| Cette semaine | À ÉCRIRE | |", "| Ce mois-ci | À ÉCRIRE | |", "",
               "## 5. Ce que l'IA a bien vu, et ses erreurs", "",
               f"- L'IA seule a donné la même priorité que moi pour {sum(l['ia_seule'] == l['decision'] for l in graves)} alertes graves sur {len(graves)}.",
               "- À ÉCRIRE : une erreur de l'IA, et pourquoi.", ""]
    with open(SORTIE, "w", encoding="utf-8") as f:
        f.write("\n".join(lignes))
    print(f"Écrit : {SORTIE}. Complétez les parties « À ÉCRIRE ».")


if __name__ == "__main__":
    main()
