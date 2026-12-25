#!/bin/bash
# Prépare tout dans GitHub Codespaces : cibles, Wazuh et IA locale.
# Usage : sudo bash 1_installer.sh
# On peut le relancer sans risque, par exemple après un arrêt du Codespace.
set -eu
[ "$(id -u)" = 0 ] || { echo "Lancez : sudo bash 1_installer.sh"; exit 1; }
cd "$(dirname "$0")"
export DEBIAN_FRONTEND=noninteractive
OSSEC=/var/ossec
MARQUE="mini-soc"

echo "== 1/4 Cibles : SSH, site web, journaux"
apt-get update -qq
apt-get install -y -qq openssh-server nginx sshpass rsyslog curl gpg python3 zstd >/dev/null
mkdir -p /srv/partage /run/sshd /etc/ssh/sshd_config.d
echo "PasswordAuthentication yes" > /etc/ssh/sshd_config.d/00-mini-soc.conf
echo '$ActionFileDefaultTemplate RSYSLOG_TraditionalFileFormat' > /etc/rsyslog.d/00-mini-soc.conf
touch /var/log/auth.log && chown syslog:adm /var/log/auth.log
pgrep -x rsyslogd >/dev/null || { rm -f /run/rsyslogd.pid; rsyslogd; }
# Codespaces a déjà un sshd sur un autre port : on en ouvre un second sur le port 22
ouvert() { (echo > /dev/tcp/127.0.0.1/22) 2>/dev/null; }
ouvert || /usr/sbin/sshd -p 22 -o PidFile=/run/sshd-lab.pid -o PasswordAuthentication=yes -o UsePAM=yes
pgrep -x nginx >/dev/null || nginx

echo "== 2/4 Wazuh (quelques minutes)"
if [ ! -x $OSSEC/bin/wazuh-control ]; then
    curl -fsSL https://packages.wazuh.com/key/GPG-KEY-WAZUH | gpg --batch --yes --dearmor -o /usr/share/keyrings/wazuh.gpg
    echo "deb [signed-by=/usr/share/keyrings/wazuh.gpg] https://packages.wazuh.com/4.x/apt/ stable main" > /etc/apt/sources.list.d/wazuh.list
    apt-get update -qq
    V=$(apt-cache madison wazuh-manager | awk '$3 ~ /^4\.14\./ {print $3; exit}')
    [ -n "$V" ] || { echo "Version 4.14 de Wazuh introuvable."; exit 1; }
    apt-get install -y -qq "wazuh-manager=$V" >/dev/null
fi
if ! grep -q "$MARQUE" $OSSEC/etc/ossec.conf; then
    { echo "<!-- $MARQUE -->"; cat ossec_ajout.conf; } >> $OSSEC/etc/ossec.conf
    grep -q "/var/log/auth.log" $OSSEC/etc/ossec.conf || cat >> $OSSEC/etc/ossec.conf <<'X'
<ossec_config>
  <localfile>
    <log_format>syslog</log_format>
    <location>/var/log/auth.log</location>
  </localfile>
</ossec_config>
X
    cat local_rules_ajout.xml >> $OSSEC/etc/rules/local_rules.xml
fi
# Inutile ici, et cette base remplit tout le disque du Codespace (10 Go environ)
sed -i '/<vulnerability-detection>/,/<\/vulnerability-detection>/s/<enabled>yes/<enabled>no/' $OSSEC/etc/ossec.conf
find $OSSEC/queue/vd $OSSEC/queue/vd_updater -mindepth 1 -delete 2>/dev/null || true
$OSSEC/bin/wazuh-control restart >/tmp/wazuh.log 2>&1 || { tail -20 /tmp/wazuh.log; exit 1; }

echo "== 3/4 IA locale (environ 2 Go à télécharger)"
command -v ollama >/dev/null || curl -fsSL https://ollama.com/install.sh | sh >/dev/null 2>&1
curl -s -o /dev/null http://localhost:11434 || { nohup ollama serve >/tmp/ollama.log 2>&1 & }
for i in $(seq 30); do curl -s -o /dev/null http://localhost:11434 && break; sleep 1; done
ollama pull llama3.2 >/dev/null 2>&1

echo "== 4/4 Vérification"
erreur=0
verifier() { if eval "$2" >/dev/null 2>&1; then echo "   OK      $1"; else echo "   ERREUR  $1"; erreur=1; fi; }
verifier "SSH"            "ouvert"
verifier "Site web"       "curl -s http://127.0.0.1"
verifier "Wazuh"          "$OSSEC/bin/wazuh-control status | grep 'wazuh-analysisd is running'"
verifier "Ma règle 100010" "echo \"Jan  5 20:00:00 siem usermod[1457]: add 'support2' to group 'sudo'\" | timeout 30 $OSSEC/bin/wazuh-logtest 2>&1 | grep 100010"
verifier "IA"             "ollama list | grep llama3.2"
[ $erreur = 0 ] && echo "Tout est prêt. Ensuite : sudo bash 2_attaquer.sh" || echo "Installation incomplète : voir les lignes ERREUR."
exit $erreur
