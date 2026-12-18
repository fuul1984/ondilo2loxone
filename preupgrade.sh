#!/bin/bash
# Ondilo2Loxone: Einstellungen und geschuetzte Auth-Daten vor Upgrade sichern.
#
# Sicherheit (ab v1.1.1): Das Backup liegt kurz in /tmp (gemeinsam beschreibbar).
# Ein dort bereits vorhandenes Verzeichnis - womoeglich von einem anderen
# Benutzer angelegt oder ein Symlink - wird deshalb NICHT weiterverwendet:
# erst entfernen, dann OHNE -p neu anlegen (schlaegt fehl, falls jemand
# dazwischenfunkt), Eigentuemer pruefen. Im Zweifel wird auf das Backup
# verzichtet statt Zugangsdaten in ein fremdes Verzeichnis zu kopieren.
set -u
umask 077
LBHOME="${LBHOMEDIR:-/opt/loxberry}"
CFG="$LBHOME/config/plugins/ondilo2loxone/ondilo.cfg"
DATA_DIR="$LBHOME/data/plugins/ondilo2loxone"
BACKUP_DIR="/tmp/ondilo2loxone_upgrade"

rm -rf "$BACKUP_DIR" 2>/dev/null
if ! mkdir -m 700 "$BACKUP_DIR" 2>/dev/null; then
    echo "Ondilo2Loxone: Backup-Verzeichnis konnte nicht sicher angelegt werden - kein Backup." >&2
    exit 0
fi
if [ -L "$BACKUP_DIR" ] || [ "$(stat -c %u "$BACKUP_DIR" 2>/dev/null)" != "$(id -u)" ]; then
    echo "Ondilo2Loxone: Backup-Verzeichnis gehoert nicht dem aktuellen Benutzer - kein Backup." >&2
    exit 0
fi

[ -f "$CFG" ] && cp -p "$CFG" "$BACKUP_DIR/ondilo.cfg"
[ -f "$DATA_DIR/auth.json" ] && cp -p "$DATA_DIR/auth.json" "$BACKUP_DIR/auth.json"
[ -f "$DATA_DIR/.auth.key" ] && cp -p "$DATA_DIR/.auth.key" "$BACKUP_DIR/.auth.key"
exit 0
