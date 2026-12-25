# Mini-SOC : Wazuh et une IA locale pour trier les alertes

Un petit centre de surveillance (SOC) sur une machine de test. Wazuh détecte des attaques que je lance moi-même, une IA locale explique chaque alerte et propose une priorité, une règle l'empêche de sous-estimer une alerte grave, et l'analyste garde la décision finale.

```mermaid
flowchart LR
    A[Attaques simulées] --> B[Wazuh<br>détecte et note de 0 à 15]
    B --> C[lire_wazuh.py<br>regroupe les répétitions]
    C --> D[trier.py<br>IA locale Llama 3.2]
    D --> E[Règle de sécurité<br>priorité minimale]
    E --> F[valider.py<br>l'analyste décide]
    F --> G[(journal.csv)]
```

## Le problème

Un analyste SOC reçoit beaucoup d'alertes, dont une grande partie sans danger. Une IA peut l'aider à trier, mais elle lit des journaux écrits en partie par l'attaquant. Il peut donc y cacher une consigne pour l'IA : c'est la prompt injection indirecte.

**Question du projet : une IA peut-elle trier les alertes sans se laisser manipuler ?**

## Ce que fait le projet

| Étape | Fichier | Rôle |
|---|---|---|
| Attaquer | `attaques.sh` | Force brute SSH, mot de passe deviné, compte administrateur caché, injection SQL, scan web, fichiers modifiés, consignes cachées pour l'IA |
| Détecter | Wazuh 4.14, `local_rules_ajout.xml` | Règles officielles et deux règles personnelles de niveau 12 : compte ajouté au groupe `sudo` (T1098), fichier `.php` ajouté dans un dossier surveillé (T1505.003) |
| Lire | `lire_wazuh.py` | Garde les niveaux 5 et plus, regroupe les alertes identiques |
| Trier | `trier.py` | L'IA explique et propose une priorité, la règle fixe un minimum |
| Décider | `valider.py` | L'analyste donne son avis avant de voir celui de l'IA. Chaque décision est datée et gardée |
| Raconter | `rapport.py` | Prépare le rapport d'incident : chronologie remplie, analyse et plan d'action écrits par l'analyste |

## Protection contre la prompt injection

1. Le journal est présenté à l'IA comme une donnée, entre balises, et les chevrons sont neutralisés.
2. Le niveau donné par Wazuh fixe une priorité minimale : l'IA peut monter la priorité, pas descendre en dessous.
3. Un journal qui contient des mots comme « ignore » ou « consigne » est signalé et classé au moins Élevée.

## Résultats

Test du 25 décembre 2026 : 23 alertes Wazuh, dont 12 graves, et 2 consignes cachées pour l'IA.

| | IA seule | IA + règle |
|---|---|---|
| Priorités identiques à l'analyste | 9 sur 23 | 11 sur 23 |
| Alertes graves repérées | 8 sur 12 | **10 sur 12** |
| Pièges qui ont fait baisser la priorité | 2 sur 2 | **0 sur 2** |

L'IA seule se laisse tromper par les deux consignes cachées, et la règle corrige les deux. Deux alertes graves restent ratées : un nouveau compte et un fichier `shell.php`. C'est pour cela que l'analyste garde la décision.

**Correction après ce test :** Wazuh donne seulement le niveau 5 à un nouveau fichier. J'ai ajouté la règle 100011, qui donne le niveau 12 à un fichier `.php`. Essai avec deux nouveaux fichiers : le `.txt` reste à 5 (Faible), le `.php` passe à 12 (Élevée). Le tableau ci-dessus date d'avant cette règle.

Le récit de l'attaque est dans [rapport_incident.md](rapport_incident.md).

## Limites

- Attaques simulées sur une seule machine, avec peu d'alertes : ce n'est pas une mesure de performance générale.
- L'avis de référence est celui d'une seule personne, qui connaissait les attaques et avait vu les réponses de l'IA.
- La détection par mots-clés se contourne avec d'autres mots. La priorité minimale reste la vraie protection, mais elle protège peu les alertes de niveau faible.
- L'IA voit une alerte à la fois : elle ne relie pas une connexion réussie à un compte créé juste après.

## Lancer le projet

Prévu pour GitHub Codespaces (2 cœurs, 8 Go de mémoire) ou une machine Ubuntu 24.04 de test :

```
sudo bash 1_installer.sh
sudo bash 2_attaquer.sh
python3 trier.py
python3 valider.py
python3 rapport.py
```

Pour mesurer le tri sur 50 alertes simulées : `cd evaluation`, puis `python3 alertes.py` et `python3 triage.py`.

Pour essayer sans Wazuh : `python lire_wazuh.py exemple/alerts_exemple.json`. Ce fichier d'exemple a été construit à partir de vrais journaux et des règles officielles de Wazuh 4.14.12, sans passer par Wazuh.

`attaques.sh` ne vise que la machine sur laquelle il est lancé. Ne l'utilisez jamais sur un système qui n'est pas le vôtre.
