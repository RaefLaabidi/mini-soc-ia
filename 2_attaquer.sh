#!/bin/bash
# Lance les attaques sur cette machine, attend Wazuh, puis récupère les alertes.
# Usage : sudo bash 2_attaquer.sh
set -eu
[ "$(id -u)" = 0 ] || { echo "Lancez : sudo bash 2_attaquer.sh"; exit 1; }
cd "$(dirname "$0")"
DEBUT=$(date +%Y-%m-%dT%H:%M)
bash attaques.sh
echo; echo "Wazuh lit les journaux, attendez une minute..."
sleep 60
cp /var/ossec/logs/alerts/alerts.json alerts.json
python3 lire_wazuh.py alerts.json "$DEBUT"
# Comptes de test avec un mot de passe faible : on les supprime tout de suite
for u in victime support2; do id $u >/dev/null 2>&1 && userdel -r $u 2>/dev/null || true; done
[ -z "${SUDO_USER:-}" ] || chown "$SUDO_USER" alerts.json alertes.json
echo; echo "Ensuite : python3 trier.py, puis python3 valider.py, puis python3 rapport.py"
