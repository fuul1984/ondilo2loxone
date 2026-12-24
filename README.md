# Ondilo2Loxone – LoxBerry Plugin

Liest Messwerte deines **Ondilo ICO** (Pool/Spa-Sensor) über die offizielle
Ondilo Customer API aus und sendet sie als konfigurierbare **UDP-Telegramme**
an einen Loxone Miniserver. Zusätzlich wird ein **Heartbeat** gesendet, mit
dem der Miniserver erkennen kann, ob die Verbindung zu Ondilo aktuell steht.

## Funktionen

- **Login direkt mit E-Mail/Passwort** in der LoxBerry-Oberfläche – keine
  Weiterleitung zu einer Ondilo-Loginseite nötig (siehe Hinweis weiter unten).
- **Dynamische Sensor-Erkennung:** Es wird keine feste Sensorliste
  hinterlegt, sondern bei jeder Synchronisation abgefragt, was Ondilo für
  den Pool tatsächlich liefert. Neue Messwerte erscheinen automatisch in
  den Einstellungen.
- **Pro Sensor konfigurierbar:** eigenes UDP-Nachrichtenformat, ein-/
  ausschaltbar, mit klar sichtbarem Aktiv/Inaktiv-Status.
- **Plausibilitätsprüfung mit konfigurierbarem Ersatzwert:** pro
  Sensortyp einstellbarer Min/Max-Bereich; Werte außerhalb (oder fehlende/
  veraltete Werte) werden nicht ungeprüft weitergereicht, sondern durch
  einen **pro Sensor einstellbaren Ersatzwert** ersetzt. Der Standard liegt
  bewusst knapp außerhalb des sinnvollen Bereichs (z. B. `-1`, bei RSSI
  `-101`) statt bei einem Extremwert wie `-9999`, damit Statistik-
  Diagramme in Loxone nicht gestaucht werden. Tipp: die Wertevalidierung
  am Loxone-Eingang auf den erwarteten Bereich setzen – dann wird der
  Ersatzwert dort verworfen und der letzte gültige Wert bleibt stehen.
- **Aktualitäts-Prüfung ("Staleness"):** optional einstellbare Zeitspanne,
  nach der ein nicht mehr aktualisierter Ondilo-Messwert als veraltet gilt.
  Standardmäßig deaktiviert (`0` = aus), da Ondilos ICO Werte üblicherweise
  nur etwa stündlich aktualisiert.
- **Miniserver-Auswahl per Dropdown**, inkl. manueller IP-Eingabe als
  Fallback.
- **Sichtbarkeit bei jeder Ausführung:** Startseite zeigt die zuletzt von
  Ondilo empfangenen Rohwerte und die tatsächlich gesendeten UDP-Telegramme
  inkl. Ergebnis. Reine Heartbeat-Ticks (jede Minute) erscheinen dabei
  bewusst **nicht** im Log – nur echte Datenabrufe.
- **Wartezeit nach Fehlern:** Schlägt ein Abruf fehl, fragt das Plugin erst
  nach 5 Minuten erneut, um das Ondilo-Limit von 30 Anfragen/Stunde nicht
  aufzubrauchen. Der Button „Jetzt synchronisieren" und gespeicherte
  Einstellungen heben die Wartezeit auf.
- **Log wird täglich automatisch geleert**, bleibt dadurch dauerhaft klein.
- **Auto-Update über GitHub** (siehe [RELEASING.md](RELEASING.md) für den
  Release-Prozess).

## Installation

1. Plugin-ZIP im LoxBerry Plugin-Manager hochladen (oder das Repo per
   Auto-Update aktuell halten, siehe unten).
2. **Plugins → Ondilo2Loxone → Einstellungen** öffnen.
3. E-Mail/Passwort eingeben, Miniserver aus der Dropdown-Liste wählen,
   UDP-Port, Abfrageintervall und gewünschte Sensoren aktivieren,
   **Speichern & verbinden**.
4. Bei mehreren Pools/Spas im Account erscheint danach eine Auswahl.

## Miniserver-Einrichtung

Peripherie → Netzwerk-Geräte → **Virtueller UDP-Eingang** auf dem
konfigurierten Port. Für den Heartbeat und jeden aktivierten Sensor einen
**virtuellen UDP-Eingangsbefehl** anlegen, passend zum jeweiligen
Nachrichtenformat, z. B. bei `ONDILO_TEMPERATURE=%VALUE%`: Befehlserkennung
`ONDILO_TEMPERATURE=\v`.

Die Nachrichten-Vorlagen sind in den Einstellungen frei editierbar
(Platzhalter `%VALUE%`, `%TYPE%`, `%POOL%`).

### Heartbeat-Validierung in Loxone Config

Für die Heartbeat-Überwachung eignet sich die native **Wertevalidierung**
des virtuellen UDP-Eingangs: `Minimalwert=1`, `Maximalwert=1` (oder `1–2`),
`Standardwert=1`. Nur der **Q-Ausgang** muss verdrahtet werden (Alarm/
Benachrichtigung bei Verbindungsverlust); der AQ-Analogausgang wird nicht
benötigt. Für die Erkennung "gar keine UDP-Pakete kommen mehr an" ist
zusätzlich ein retriggerndes Monoflop sinnvoll, da die native
Wertevalidierung dafür kein eigenes Timeout-Feld bietet.

## Direkte Ondilo-Anmeldung – wichtiger Hinweis

Ondilo dokumentiert offiziell nur einen browserbasierten OAuth2-Login. Es
gibt keine dokumentierte Möglichkeit, Benutzername/Passwort direkt per API
einzureichen. Damit trotzdem nur E-Mail/Passwort in der LoxBerry-Oberfläche
nötig ist, emuliert `ondilo_api.pm` serverseitig, was ein Browser tun würde
(Login-Seite laden, Formular erkennen, ausfüllen, absenden, Weiterleitungen
folgen).

**Das ist Best-Effort und kann brechen**, wenn Ondilo die Login-Seite
strukturell ändert oder eine Sicherheitsabfrage (Captcha, 2FA,
Bestätigungs-E-Mail) einblendet. Schlägt die Anmeldung fehl, wird das im
Log protokolliert – bitte in dem Fall einen Log-Ausschnitt melden, damit
die Felderkennung in `ondilo_api::login_with_password()` nachgezogen werden
kann.

Das Passwort wird, falls angegeben, lokal gespeichert, damit nach einem
Tokenverfall automatisch neu angemeldet werden kann (AES-256-CBC via
OpenSSL, Schlüssel unter `data/plugins/ondilo2loxone/.auth.key`,
Dateirechte `0600`). **Ehrlich eingeordnet:** Schlüssel und Geheimtext liegen
auf demselben Gerät im selben Verzeichnis – das ist eine Verschleierung
und schützt nur dann, wenn jemand die Passwortdatei allein erwischt, **nicht**
gegen jemanden mit Lesezugriff auf das Plugin-Datenverzeichnis (oder ein
vollständiges LoxBerry-Backup). Der eigentliche Schutz sind die Dateirechte.
Verwende deshalb für Ondilo ein Passwort, das du nirgends sonst nutzt, und
nutze vor dem Weitergeben/Entsorgen des LoxBerry in den Einstellungen
**„Abmelden & Zugangsdaten löschen"**. Ein Deinstallieren des Plugins lässt
die Daten absichtlich liegen (siehe `uninstall.sh`), damit Updates über den
Plugin-Manager keine Einstellungen verlieren.

Lehnt Ondilo die automatische Neuanmeldung ab (z. B. Passwort geändert),
pausiert das Plugin die Versuche mit steigendem Abstand (5 Min, 15 Min,
1 Std, dann 6 Std), um das Konto nicht zu sperren. Ein neu eingegebenes
Passwort in den Einstellungen hebt die Pause sofort auf.

## Sicherheit

- Konfigurationsseiten liegen unter `webfrontend/htmlauth/` – nur nach
  LoxBerry-Login erreichbar.
- Token und (optional) Passwort liegen verschleiert (siehe oben) mit
  `0600`-Rechten in `data/plugins/ondilo2loxone/` (`auth.json`, `.auth.key`),
  niemals im Web-Verzeichnis. Alle Dateien werden von Anfang an mit
  restriktiven Rechten angelegt.
- Alle Ondilo-Aufrufe laufen über HTTPS mit Zertifikatsprüfung; das
  Login-Formular wird nur an `*.ondilo.com` gesendet.
- **CSRF-Schutz:** Alle Aktionen, die etwas ändern (Speichern, Plugin
  an/aus, Pool wählen, Synchronisieren, Abmelden), akzeptieren nur POST von
  der eigenen Seite. Hintergrund: Der Browser sendet die gespeicherte
  LoxBerry-Anmeldung auch bei Anfragen fremder Webseiten mit.
- Daten aus der Ondilo-API (Messart-Namen, Pool-ID) werden geprüft, bevor
  sie als Config-Schlüssel, HTML oder in API-Pfaden verwendet werden.
- UDP-Nachrichten werden vor dem Versand von Steuerzeichen befreit und in
  der Länge begrenzt.
- Alle Formulareingaben (E-Mail, IP, Port, Intervalle, Nachrichten) werden
  serverseitig validiert; alle Ausgaben auf den Einstellungsseiten sind
  HTML-escaped (inkl. Apostroph).
- Config- und Auth-Schreibzugriffe sind per `flock()` gegen gleichzeitige
  Zugriffe (Scheduler vs. Web-Oberfläche) abgesichert.
- Der Scheduler verhindert über eine Lock-Datei, dass sich zwei Läufe
  überlappen (z. B. Cron-Tick und manuelles "Jetzt synchronisieren").

## API-Limits

Ondilo begrenzt Anfragen auf ca. 30 pro Stunde und Nutzer. Das minimal
einstellbare Abfrageintervall liegt deshalb bei 2 Minuten; sinnvoll sind
15 Minuten oder mehr, da das ICO ohnehin nur etwa stündlich neue Werte
liefert. Der Heartbeat (Standard: alle 60 Sekunden) ruft **keine**
Ondilo-API auf und ist von diesem Limit nicht betroffen.

## Bekannte Einschränkungen

- Die Formular-Emulation für die Direktanmeldung ist von Ondilos Login-
  Seite abhängig und kann bei Änderungen dort brechen (siehe oben).
- Manche Ondilo-Konten liefern für bestimmte Sensortypen (z. B. `salt`,
  `tds`) `is_valid=ja` aber ohne Wert, wenn das jeweilige Gerät den Sensor
  gar nicht verbaut hat – rein informativ, keine Fehlfunktion.

## Versionshistorie

Siehe [CHANGELOG.md](CHANGELOG.md).

## Release-Prozess / Auto-Update

Siehe [RELEASING.md](RELEASING.md).
