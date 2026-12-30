# Testbericht · ourTime für Home Assistant 0.1.3

## Geprüft

- Die Integration liest Einzelregeln aus 0.1.2. Der Test im Optionsdialog von Home Assistant Core ergänzt eine zweite Kategorie, prüft leere Auswahlen, liest gespeicherte IDs zurück und benennt eine Kategorie um. Die Regel bleibt zugeordnet.
- Weitere Tests prüfen überlappende Zeitfenster, Mitternacht, Wetterbegründungen und die freie Auswahl von Kategorien ohne Regel. Der Browser prüft den Minutenwechsel in der Karte und die Anzeige für ganztägige Regeln und feste Termine.

- 29 bestandene Python-Tests zu Kalenderterminen, Teilnahmelisten, Gruppen, Archivierung, Zeitbudget, Rücknahme, Markdown, WebDAV und fehlerhaften Eingaben. Neue Fälle prüfen die Wetterzustände, ausgefallene Wetterdaten, Uhrzeitgrenzen, Mitternacht, mehrere Regeln und den Vorrang heutiger Termine bei Personen- und Zeitfiltern.
- Home Assistant Core 2026.12.3 unter Python 3.14 mit isolierter Konfiguration und einem temporären HTTPS-WebDAV-Server. Verbindung, fehlerhaftes Passwort, Schreibschutz, Benutzerberechtigungen, ETag-Wiederverwendung, neue Profile, gemeinsame Abschlüsse, Folgezyklen, veraltete UIDs, spontane Erlebnisse, Auswertungen und Entladen liefen erfolgreich. Die JS-Ressource wurde im Frontend registriert und per HTTP abgerufen.
- Der deutsche Assist-Agent verarbeitete vier Texteingaben. Das optionale Push-Skript wurde mit einem simulierten Benachrichtigungsdienst und drei verschiedenen Rückmeldungen getestet. Auch das Paket für die Samstagsidee wurde im Test geladen.
- Chromium mit Playwright und den echten Board-Attributen aus dem Core-Test. Bei 320, 390 und 900 CSS-Pixeln wurden Navigation, Auswahl, Formulare und Aktionsdaten geprüft. Auch der visuelle Editor und die schreibgeschützte Anzeige bestanden die Tests. Die HA-Kartenelemente, Icons und Serviceaufrufe waren im Browser simuliert.
- Der Optionsdialog im Core-Test speicherte Regeln, erkannte die fehlende Wetter-Entität und erlaubte das Umstellen auf reine Zeitfenster. Simulierte Zustandsänderungen von `weather.test` aktualisierten Aktion und Sensor ohne weitere Dateiabrufe. Die Karte wurde auch bei fehlenden Treffern und für geplante Aktivitäten geprüft.
- Beim Datenaustauschtest der Vorversion 0.1.1 wurde das gleiche Markdown-Format verwendet. Der Originalcode des Obsidian-Plugins 0.1.4 las 16 Testdateien mit sieben Erlebnissen einschließlich einer Idee mit Priorität und zweiwöchigem Folgeintervall. In Gegenrichtung las die HA-Integration 17 vom Plugin erzeugte Markdown-Datensätze einschließlich eines Serienendes. Die Obsidian-YAML-Funktionen stammten dabei aus dem Testadapter des Plugins.
- Ruff und die JavaScript-Syntaxprüfung liefen ohne Fehler. Die Testumgebung meldete die üblichen Hinweise zu benutzerdefinierten Integrationen, Netzwerkadapter-Simulation, optionaler Kompression und veralteten Funktionen in Testabhängigkeiten.

## Grenzen

Kein Zugriff auf ein produktives System. Die Tests ersetzen keinen Test mit einer konkreten Nextcloud-Installation, einem realen iPhone oder Mikrofon, einem Pixoo64, einem ESPHome-Display oder einem vollständigen Lovelace-Dashboard. Das Repository wurde nicht bei HACS veröffentlicht oder von HACS geprüft. Ältere HA-Versionen wurden nicht getestet.

## Tests aus dem Quellpaket wiederholen

In einer eigenen Entwicklungsumgebung mit Python 3.14, OpenSSL, Node.js, npm und den Systembibliotheken für Home Assistant und Chromium ausführen. Für die HA-Bildverarbeitung kann libturbojpeg erforderlich sein. Der Integrationstest verwendet lokal Port 19171 sowie einen dynamisch gewählten HTTPS-Port. Die Netzwerkadapter werden für den Test ausgeblendet.

```bash
python3.14 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements-test.txt
python -m pytest -q tests/test_model.py
python tests/core.py generated.json
npm install
npx playwright-core install chromium
node tests/card.mjs board.json weather-board.json
ruff check custom_components tools tests
node --check custom_components/ourtime/www/ourtime-card.js
```

Die drei JSON-Dateien enthalten synthetische Testdaten. Mit der Umgebungsvariable CHROMIUM kann ein vorhandenes Chromium gewählt werden. Der zusätzliche Vergleich mit dem originalen Obsidian-Code erfordert separat den Quellcode von ourTime 0.1.4.
