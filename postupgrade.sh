#!/bin/bash
# Ondilo2Loxone: Einstellungen/Auth-Daten nach Upgrade wiederherstellen.
#
# Sicherheit (ab v1.1.1): Es wird nur aus einem Backup-Verzeichnis
# wiederhergestellt, das dem aktuellen Benutzer gehoert, kein Symlink ist und
# nicht fuer andere zugreifbar ist - sonst koennte ein untergeschobenes
# Verzeichnis eine fremde Konfiguration/einen fremden Token einspielen.
set -u
umask 077
LBHOME="${LBHOMEDIR:-/opt/loxberry}"
CFG_DIR="$LBHOME/config/plugins/ondilo2loxone"
CFG="$CFG_DIR/ondilo.cfg"
DATA_DIR="$LBHOME/data/plugins/ondilo2loxone"
BACKUP_DIR="/tmp/ondilo2loxone_upgrade"
mkdir -p "$CFG_DIR" "$DATA_DIR"

SAFE=0
if [ -d "$BACKUP_DIR" ] && [ ! -L "$BACKUP_DIR" ] \
   && [ "$(stat -c %u "$BACKUP_DIR" 2>/dev/null)" = "$(id -u)" ] \
   && [ "$(stat -c %a "$BACKUP_DIR" 2>/dev/null)" = "700" ]; then
    SAFE=1
fi

if [ "$SAFE" = "1" ]; then
    [ -f "$BACKUP_DIR/ondilo.cfg" ] && cp -p "$BACKUP_DIR/ondilo.cfg" "$CFG"
    [ -f "$BACKUP_DIR/auth.json" ] && cp -p "$BACKUP_DIR/auth.json" "$DATA_DIR/auth.json"
    [ -f "$BACKUP_DIR/.auth.key" ] && cp -p "$BACKUP_DIR/.auth.key" "$DATA_DIR/.auth.key"
    rm -rf "$BACKUP_DIR"
elif [ -e "$BACKUP_DIR" ] || [ -L "$BACKUP_DIR" ]; then
    echo "Ondilo2Loxone: Backup-Verzeichnis nicht vertrauenswuerdig - es wird nichts wiederhergestellt." >&2
fi

[ -f "$CFG" ] || touch "$CFG"
chown -R loxberry:loxberry "$CFG_DIR" "$DATA_DIR" 2>/dev/null || true
chmod 750 "$DATA_DIR" 2>/dev/null || true
chmod 600 "$CFG" 2>/dev/null || true
[ -f "$DATA_DIR/auth.json" ] && chmod 600 "$DATA_DIR/auth.json" 2>/dev/null || true
[ -f "$DATA_DIR/.auth.key" ] && chmod 600 "$DATA_DIR/.auth.key" 2>/dev/null || true
# Neue CGI-/Skriptdateien (z. B. logout.cgi) ausfuehrbar machen
find "$LBHOME/webfrontend/htmlauth/plugins/ondilo2loxone" -name "*.cgi" -exec chmod +x {} \; 2>/dev/null || true
find "$LBHOME/bin/plugins/ondilo2loxone" -name "*.pl" -exec chmod +x {} \; 2>/dev/null || true
exit 0
