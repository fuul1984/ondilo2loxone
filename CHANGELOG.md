# Changelog

## v1.1.0
- **Ersatzwerte pro Sensor konfigurierbar:** Für unplausible, fehlende oder
  veraltete Messwerte wird nicht mehr fest `-9999` gesendet, sondern ein pro
  Sensor in den Einstellungen einstellbarer Ersatzwert. Leer lassen =
  Standardwert.
- **Neue, weniger extreme Standardwerte:** `-1` (Temperatur, pH, ORP, Salz,
  TDS, Batterie), `-101` (RSSI), `-1` für unbekannte Sensortypen. So werden
  Loxone-Statistiken nicht mehr durch einen Ausreißer bei -9999 gestaucht.
- **Hinweis zum Update:** Wer in Loxone bisher auf `-9999` filtert, muss
  die Logik anpassen oder in den Einstellungen `-9999` als Ersatzwert
  wieder eintragen.

## v1.0.0
Erste als stabil markierte Version. Funktional identisch zu v0.1.2, kein
Code geändert – lediglich Dokumentation (README/CHANGELOG) aufgeräumt und
konsolidiert, nachdem sich die Auto-Update-Kette über GitHub in der Praxis
bewährt hat.

## v0.1.0 – v0.1.2 – Sicherheits-/Stabilitäts-Audit, Auto-Update
- **Lock gegen parallele Scheduler-Läufe:** Cron-Tick und manuelles "Jetzt
  synchronisieren" können sich nicht mehr überlappen.
- **Lock für Config-/Auth-Schreibzugriffe:** Scheduler (Tokenrefresh) und
  Web-Oberfläche (Login/Speichern) überschreiben sich nicht mehr
  gegenseitig bei gleichzeitigem Zugriff.
- **Stille Fehler beseitigt:** fehlgeschlagene Schreibvorgänge (Status/
  Debug-Datei) werden jetzt geloggt statt verschluckt.
- **`/tmp`-Backup beim Upgrade abgesichert** (`0700` statt Standard-Umask).
- **`postinstall.sh` vereinfacht:** keine veraltete Kopie der Default-Werte
  mehr – `config.pm` ist einzige Quelle der Wahrheit.
- **Ondilo-Rate-Limit berücksichtigt:** Mindest-Abfrageintervall auf 2
  Minuten angehoben (vorher 1).
- **GitHub Auto-Update** eingerichtet (`release.cfg`/`prerelease.cfg`,
  `[AUTOUPDATE]` in `plugin.cfg`).

## v0.0.16 – v0.0.17 – Zeitstempel-Bug behoben
- **Kritischer Bugfix:** Ondilos `value_time` kommt teils als
  `"2026-09-04 20:13:35"` (Leerzeichen statt "T", kein "Z") statt striktem
  ISO 8601. Der bisherige Parser verwarf dabei stillschweigend die
  komplette Uhrzeit und nahm Mitternacht an – dadurch erschienen frische
  Werte als viele Stunden alt und wurden faelschlich als "veraltet"
  markiert, unabhängig vom eingestellten Schwellwert. Der Parser akzeptiert
  jetzt beide Formate (mit/ohne "T", mit/ohne "Z"/Millisekunden/Offset).
- Detailliertes Logging pro Sensor ergänzt (Rohwert, `value_time`, Alter in
  Minuten, Stale-/Gültigkeits-Status) – vorher nur in der Detailansicht
  sichtbar, jetzt direkt im Logfile.

## v0.0.13 – v0.0.15 – Plausibilität & Aktualität
- Heartbeat-Status spiegelt jetzt die tatsächliche Ondilo-Konnektivität
  wider (0/1) statt eines festen Werts.
- Pro Sensor konfigurierbarer Plausibilitätsbereich (Min/Max), Sentinel `-9999` für
  ungültige Werte (seit v1.1.0 konfigurierbar).
- Aktualitäts-Prüfung ("Staleness") auf Basis von Ondilos `value_time`
  ergänzt, standardmäßig deaktiviert.

## v0.0.8 – Wichtig: Datenverlust bei Neuinstallation behoben
Bis einschließlich v0.0.7 löschte `uninstall/uninstall.sh` bei jeder
(De-)Installation kommentarlos Konfiguration, Login-Token und
verschlüsseltes Passwort – auch beim einfachen Hochladen eines neuen
Plugin-ZIPs, da LoxBerry dafür intern denselben Uninstall-Schritt nutzt.
Ab v0.0.8 löscht die Deinstallation nur noch das Logverzeichnis;
Konfiguration/Zugangsdaten bleiben bei jedem Update erhalten.
`preupgrade.sh`/`postupgrade.sh` sichern zusätzlich nach `/tmp` als zweites
Sicherheitsnetz.

## v0.0.4 – v0.0.7 – Dynamische Sensoren, Sichtbarkeit, UDP-Format
- UDP-Format an `ONDILO_<TYP>=<WERT>` angeglichen (z. B.
  `ONDILO_TEMPERATURE=24.5`).
- Dynamische Sensor-Erkennung statt fester Liste – neue Ondilo-Messwerte
  erscheinen automatisch in den Einstellungen.
- Detailprotokoll je Lauf (`last_run.json`): empfangene Rohwerte und
  gesendete UDP-Telegramme inkl. Ergebnis, auf der Startseite sichtbar.
- Aktiv/Inaktiv-Anzeige pro Sensor schrittweise verbessert (Badges,
  Toggle-Optik, schließlich rein natives `<label>`-HTML ohne JavaScript-
  Abhängigkeit für zuverlässiges Umschalten in jedem Browser).
- Log täglich automatisch zurückgesetzt, Heartbeat-Ticks nicht mehr im Log/
  in der Detailansicht sichtbar.

## v0.0.1 – Erste Version
Erste lauffähige Version, danach grundlegend robuster gemacht: feste
`/opt/loxberry/...`-Pfade statt dynamischer `LoxBerry::System`-Variablen,
eigenständige kleine Perl-Module statt einer großen Bibliothek, Cronjob per
`cron/cron.01min`, Miniserver-Auswahl per Dropdown mit Fallback, direkte
Ondilo-Anmeldung mit E-Mail/Passwort statt Browser-Weiterleitung.
