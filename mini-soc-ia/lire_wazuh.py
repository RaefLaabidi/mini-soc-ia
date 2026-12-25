"""Étape 1 : lit les alertes de Wazuh, regroupe les répétitions, écrit alertes.json.

Usage : python lire_wazuh.py alerts.json [début]
Exemple : python lire_wazuh.py alerts.json 2027-01-05T20:30
"""
import json
import sys

NIVEAU_MIN = 5  # below this, Wazuh itself considers the event as normal activity


def champ(alerte, *noms):
    """First non-empty field among several possible names in alert['data']."""
    data = alerte.get("data") or {}
    for nom in noms:
        if data.get(nom):
            return str(data[nom])
    return ""


def windows(alerte):
    """Windows alerts have no full_log: build one short line from the event fields."""
    win = (alerte.get("data") or {}).get("win") or {}
    systeme, ev = win.get("system") or {}, win.get("eventdata") or {}
    if not systeme:
        return None
    # In 4732 the account added is a SID, so targetUserName is the GROUP that changed
    groupe = systeme.get("eventID") in ("4728", "4732")
    morceaux = [f"événement Windows {systeme.get('eventID', '?')}"]
    if ev.get("targetUserName"):
        morceaux.append(f"{'groupe' if groupe else 'compte'} visé: {ev['targetUserName']}")
    if ev.get("subjectUserName") not in (None, "", "-"):
        morceaux.append(f"fait par: {ev['subjectUserName']}")
    ip = ev.get("ipAddress", "")
    return {"journal": ", ".join(morceaux), "ip": "" if ip == "-" else ip, "cible": ev.get("targetUserName", "")}


def lire(chemin):
    with open(chemin, encoding="utf-8", errors="replace") as f:
        for ligne in f:
            try:
                yield json.loads(ligne)
            except json.JSONDecodeError:
                continue  # last line may be half written


def utile(alerte, debut):
    """Drop low levels, configuration checks (sca) and anything before the start time."""
    regle = alerte.get("rule") or {}
    return (int(regle.get("level", 0)) >= NIVEAU_MIN and "sca" not in (regle.get("groups") or [])
            and alerte.get("timestamp", "") >= debut)


def regrouper(alertes):
    """Same rule + same source address + same file = one line, with a counter."""
    groupes = {}
    for a in alertes:
        regle = a["rule"]
        fichier = (a.get("syscheck") or {}).get("path", "")
        win = windows(a) or {}
        cle = (regle.get("id"), champ(a, "srcip") or win.get("ip", ""), fichier, win.get("cible", ""))
        g = groupes.setdefault(cle, {"premiere": a, "nb": 0, "journaux": []})
        g["nb"] += 1
        log = a.get("full_log") or win.get("journal", "")
        if log and log not in g["journaux"]:
            g["journaux"].append(log)
    return groupes


def main():
    if len(sys.argv) not in (2, 3):
        sys.exit(__doc__)
    debut = sys.argv[2] if len(sys.argv) == 3 else ""
    brutes = [a for a in lire(sys.argv[1]) if utile(a, debut)]
    sortie = []
    for (regle_id, ip, fichier, _), g in regrouper(brutes).items():
        a = g["premiere"]
        regle = a["rule"]
        # Keep the longest log: hidden instructions make a line longer than the others
        journal = max(g["journaux"], key=len, default="")[:400]
        sortie.append({
            "date": a.get("timestamp", ""), "machine": (a.get("agent") or {}).get("name", ""),
            "regle": regle_id, "niveau": int(regle["level"]), "description": regle.get("description", ""),
            "mitre": (regle.get("mitre") or {}).get("id", []),
            "technique": (regle.get("mitre") or {}).get("technique", []),
            "ip": ip, "fichier": fichier, "nb": g["nb"], "journal": journal})
    sortie.sort(key=lambda x: x["date"])
    for i, x in enumerate(sortie, 1):
        x["id"] = i
    with open("alertes.json", "w", encoding="utf-8") as f:
        json.dump(sortie, f, ensure_ascii=False, indent=1)
    print(f"{len(brutes)} alertes Wazuh gardées (niveau {NIVEAU_MIN} et plus), {len(sortie)} lignes à trier. Écrit : alertes.json")


if __name__ == "__main__":
    main()
