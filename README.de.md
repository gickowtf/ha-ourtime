# ourTime für Home Assistant

[English](README.md) · [Obsidian-Plugin](https://github.com/gickowtf/obsidian-ourtime)

Eine gemeinsame Idee für mehrere Menschen erscheint in jeder passenden To-do-Liste. Wenn alle zusammen Fahrrad gefahren sind, reicht ein Abschluss. Die Familienstatistik zählt das Erlebnis einmal, jedes beteiligte Profil bekommt seinen eigenen Eintrag in der Auswertung. Obsidian bleibt der Ort für eure Notizen und das Fotoalbum.

Diese Version unterstützt einen ourTime-Ordner mit Schema 1 aus dem Obsidian-Plugin 0.1.4. Getestet mit Home Assistant Core 2026.12.3. Die Karte ist in der Integration enthalten. Du brauchst weder einen separaten Dienst noch KI, MQTT oder eine laufende Obsidian-App. Home Assistant muss deine Nextcloud über HTTPS erreichen können. Bei einer lokal erreichbaren Nextcloud funktioniert der Kern der Integration auch ohne Internet. Obsidian bleibt wie bisher offline nutzbar.

## Für heute · Wetter und Uhrzeit

1. Ordne deinen Ideen in ourTime Kategorien zu. Nach der Synchronisation kannst du in der Karte auf **Aktualisieren** tippen.
2. Öffne in Home Assistant **Einstellungen → Geräte & Dienste → ourTime → Konfigurieren**. Wähle unter **Für heute · Wetter-Entität** deine vorhandene Entität aus der Domäne `weather`. Für reine Zeitregeln kannst du das Feld leer lassen.
3. Füge unter **Für heute · Regeln für Kategorien** eine oder mehrere Regeln hinzu und speichere sie. Die Auswahl erscheint, sobald mindestens eine Kategorie vorhanden ist.

Über das Stiftsymbol kannst du einer vorhandenen Regel weitere Kategorien hinzufügen. Wählst du „Draußen“ und „Abenteuer“ gemeinsam aus, gilt die Regel für Ideen aus jeder der beiden Kategorien. Die Übersicht zeigt die Namen, die eingestellten Zeiten und die Wetterauswahl. Vorhandene Einzelregeln aus 0.1.2 bleiben erhalten. Umbenennungen in Obsidian ändern die Zuordnung nicht.

| Beispielkategorien | Von | Bis | Erlaubtes Wetter |
| --- | --- | --- | --- |
| Draußen, Abenteuer | 09:00 | 19:00 | Gutes Wetter |
| Basteln | 00:00 | 00:00 | Regen |
| Vorlesen | 18:00 | 20:30 | Feld leer lassen |

Diese Beispiele sind frei wählbar. Bei mehreren Wetterzuständen genügt ein Treffer. „Gutes Wetter“ umfasst sonnig und leicht bewölkt, „Trocken“ zusätzlich bewölkt und klare Nacht. „Regen“ umfasst Regen, Starkregen, Gewitter mit Regen und Schneeregen. Einzelne Bedingungen lassen sich auch direkt auswählen. Die Integration liest den aktuellen Zustand der gewählten Entität. Sie ruft keine Vorhersage ab.

Die Zeit gilt für den **Start** in der lokalen Zeitzone von Home Assistant. Ab 19:00 entfallen im Beispiel spontane Vorschläge aus „Draußen“ und „Abenteuer“. Gleiche Uhrzeiten bedeuten ganztägig. Ein Fenster von 21:00 bis 01:00 reicht über Mitternacht. Wetter und Zeit müssen in derselben Regel passen. Für zwei alternative Zeitfenster legst du zwei Regeln für dieselbe Kategorie an.

Die Karte erklärt, warum eine spontane Idee passt. Wenn das Wetter Teil der passenden Regel ist, siehst du den aktuellen Zustand, etwa „Gerade ist es sonnig.“ Bei einem begrenzten Zeitfenster zählt die Karte die restliche Zeit bis zum Ende herunter, etwa „Noch 1 Std. 20 Min. bis 19:00 Uhr“. Das ist die verbleibende Zeit zum Starten. Bei mehreren passenden Regeln für dieselbe Kategorie gilt das längste aktuell passende Fenster. Eine ganztägige Regel braucht keinen Countdown.

**Reihenfolge der Vorschläge**

- Innerhalb der ausgewählten Personen und des Zeitbudgets haben offene ourTime-Ideen mit heutigem Wunschtermin oder heute fälliger Wiederholung Vorrang. Für sie gelten die Wetter- und Zeitregeln auch bei „Andere Idee“ nicht. Externe Kalender werden nicht ausgewertet.
- Ohne heutigen Termin greift die bisherige Gewichtung unter den passenden Ideen. Frühere Wunschtermine nehmen daran teil. Künftige Termine warten bis zu ihrem Datum. Kategorien ohne Regel und Ideen ohne Kategorie sind jederzeit möglich.
- Fehlen Wetterdaten, setzt ourTime wetterabhängige Vorschläge aus. Die Karte zeigt die übrigen offenen Ideen mit dem jeweiligen Grund im aufklappbaren Bereich. Die normalen To-do-Listen bleiben vollständig.
- Die Regeln gelten für die Karte, die Vorschlagssensoren und `ourtime.suggest` einschließlich der Beispiele für Assist und Push. Ein Wetterwechsel oder das Ende eines Zeitfensters aktualisiert die Auswahl lokal. Der Nextcloud-Abruf behält sein Intervall.

## Warum diese Idee heute passt

Wähle die Priorität unter **Neue Idee** in der Karte. Zur Wahl stehen 💭 Irgendwann, 🙂 Wäre schön, ❤️ Liegt mir am Herzen und ⭐ Versprochen. Bisherige Ideen starten mit „Wäre schön“. Die Vorschläge zeigen die Priorität, die Wartezeit, das letzte gemeinsame Erlebnis und einen vorhandenen Wunschtermin.

Wähle in den Einstellungen den **Standardinitiator**. Wenn du selbst mitmachst, zählen für deine Zeit mit einem Kind nur Erlebnisse, bei denen ihr beide dabei wart. Bei mehreren Personen gibt die längste Pause den Ausschlag. Ohne gemeinsame Einträge zeigt die App das ausdrücklich an. Bei Einzelaktivitäten zählen nur allein verbrachte Momente.

Jeder Tag seit dem letzten gemeinsamen Erlebnis zählt standardmäßig vier Punkte. Für jeden Tag seit dem Anlegen oder dem letzten Abschluss der Idee kommt ein Punkt dazu. Beide Gewichte lassen sich von 0 bis 5 einstellen. Obsidian und Home Assistant speichern diese Werte getrennt. Bestehende Einstellungen bleiben erhalten. Ab dem Wunschtermin steigt die Priorität automatisch.

Beim Abschließen einer Idee kannst du einmalig, sofort wieder, in einer Woche, in einem Monat oder ein eigenes Intervall wählen. Bereits gespeicherte Intervalle sind vorausgewählt. Bei Teilabschlüssen entscheidest du erst, wenn die Runde für alle beendet ist.

Aktualisiere alle Obsidian-Geräte auf 0.1.4 oder neuer und die Integration auf 0.1.3. Starte Home Assistant neu und lade das Dashboard neu. Native To-do-Listen und Push-Aktionen führen die bestehende Wiederholung ohne Rückfrage fort.

## Mit HACS installieren

Öffne *HACS → ⋮ → Benutzerdefinierte Repositories*. Trage `https://github.com/gickowtf/ha-ourtime` ein und wähle den Typ *Integration*. Füge das Repository hinzu, lade ourTime in HACS herunter und starte Home Assistant neu. Den zweiten Schritt der folgenden Anleitung kannst du dann überspringen.

## In fünf Schritten zur ersten Idee

1. **Ordner prüfen.** Lege mindestens ein Profil im Obsidian-Plugin an. Warte auf die Synchronisation und prüfe in Nextcloud, ob du unter dem ourTime-Ordner den Unterordner `People` mit Markdown-Dateien siehst. Erstelle vor dem ersten Schreibtest eine Sicherung oder nutze eine Kopie.
2. **Dateien kopieren.** Lade den Quellcode über *Code → Download ZIP* und entpacke ihn. Kopiere den enthaltenen Ordner `custom_components/ourtime` nach `/config/custom_components/ourtime`. Vorhandene andere Komponenten bleiben erhalten. Am Ende muss `/config/custom_components/ourtime/manifest.json` existieren. Starte Home Assistant vollständig neu.
3. **Verbinden.** Öffne *Einstellungen → Geräte & Dienste → Integration hinzufügen → ourTime*. Trage den vollständigen HTTPS-WebDAV-Pfad zum ourTime-Ordner, den Nextcloud-Benutzernamen und ein eigenes App-Passwort ein. Beginne mit dem WebDAV-Pfad aus den Nextcloud-Dateieinstellungen und hänge den relativen Ordnerpfad an. Ein Freigabelink oder die Adresse der Weboberfläche funktioniert hier nicht.

   ```text
   https://cloud.example.org/remote.php/dav/files/benutzer/Obsidian/Mein%20Vault/ourTime/
   ```

   Ideal ist ein eigenes Nextcloud-Konto, dem nur dieser Ordner freigegeben wurde. Dann gilt der Pfad aus Sicht dieses Kontos. HTTPS-Zertifikat und Hostname müssen für Home Assistant gültig sein. Weiterleitungen werden abgelehnt.
4. **Dashboard öffnen.** Lade das Frontend vollständig neu. Öffne *Dashboard bearbeiten → Karte hinzufügen → ourTime*. Im visuellen Editor stehen Titel, Person oder Gruppe, Zeitbudget und das Ausblenden der Schreibaktionen zur Wahl. Als manuelle Karte genügt

   ```yaml
   type: custom:ourtime-card
   ```

5. **Schreibzugriff freigeben.** Prüfe zuerst die Personen und offenen Ideen. Öffne dann die Integration und wähle *Konfigurieren → Neue Markdown-Dateien schreiben*. Wähle bei Bedarf deinen Standardinitiator und entscheide, ob er automatisch teilnimmt. Die HA-Einstellung ist unabhängig von deinen Obsidian-Geräten. Das Abrufintervall beträgt anfangs 60 Sekunden und lässt sich zwischen 15 und 3600 Sekunden einstellen.

**Probiere es aus.** Lege in der Karte eine Idee „Steine bekleben“ für zwei Personen an. Entferne bei Bedarf den Initiator aus der Auswahl. Kontrolliere beide Listen. Tippe auf *Erledigt*, prüfe die Teilnahme und schließe einmal ab. Nach der nächsten Synchronisation siehst du das Erlebnis auch in Obsidian. Fotos und Notizen kannst du dort ergänzen.

## Die Karte im Alltag

- **Ideen** zeigt Vorschläge anhand der Wartezeit seit dem letzten Erlebnis, des Alters der Idee und des Wunschdatums. Eine lange Pause erhöht das Gewicht. *Andere Idee* wechselt den Vorschlag. Das Zeitbudget schließt Ideen mit längerer Schätzung aus. Ideen ohne Angabe bleiben sichtbar.
- **Neue Idee** speichert einen Plan. Mit *Nach Abschluss wieder anbieten* erhält z. B. Schach direkt nach jedem Abschluss eine neue Runde. Für zeitliche Wiederholungen aus Obsidian respektiert die Karte das nächste Datum.
- **Erledigt** öffnet die Teilnehmerauswahl. Hat nur ein Teil mitgemacht, kannst du die Idee für die übrigen Personen offen lassen. Die tatsächliche Dauer ist optional. Bei *Erlebnis* entsteht direkt ein Journaleintrag ohne vorherigen Plan.
- **Verlauf** zeigt die letzten acht gemeinsamen Journaleinträge und lässt sich innerhalb dieser Auswahl filtern. Das vollständige Album und die Fotos bleiben in Obsidian.
- **Familie** zeigt Woche, Monat, erfasste Minuten und die einzelnen Profile. Ein Klick auf eine Person öffnet deren Ideen.

Erweiterte Konfiguration siehe `examples/lovelace.yaml`. `person` erwartet eine Profil- oder Gruppen-ID aus den Attributen von `sensor.ourtime_board`. Der Startfilter lässt sich auf der Karte wechseln. `read_only: true` blendet Schreibaktionen auf dieser Karte aus. Der globale Schreibschutz in der Integration sperrt auch Aktionen und native Listen.

## Entitäten und Aktionen

Die tatsächlichen Entitätsnamen stehen im Gerät *ourTime*. Bereits vergebene oder manuell geänderte Namen können abweichen. Neue Profile erscheinen beim nächsten Abruf. Archivierte Profile werden nicht mehr angeboten. Planeinträge mit fehlenden oder archivierten, noch ausstehenden Teilnehmern bleiben bis zur Korrektur in Obsidian ausgeblendet.

| Beispiel | Bedeutung |
| --- | --- |
| `todo.ourtime_family` | Alle verfügbaren Ideen, pro Idee ein Eintrag |
| `todo.ourtime_sam` | Ideen mit Sam als noch ausstehendem Teilnehmer |
| `sensor.ourtime_board` | Anzahl und Daten für die Karte |
| `sensor.ourtime_suggestion_person` | Namen der vorgeschlagenen Personen |
| `sensor.ourtime_open` | Verfügbare Ideen |
| `sensor.ourtime_last_activity` | Datum des letzten Erlebnisses |
| `sensor.ourtime_days_since` | Tage seit dem letzten Erlebnis |
| `sensor.ourtime_weekly` und `sensor.ourtime_monthly` | Erlebnisse seit Montag bzw. Monatserstem |
| `sensor.ourtime_minutes` | Tatsächlich eingetragene Minuten seit Montag |
| `sensor.ourtime_suggestion` | Titel mit UID und Teilnehmern als Attribute |

Die sieben Werte von `open` bis `suggestion` gibt es auch je Profil, etwa `sensor.ourtime_sam_days_since`. Ohne erfasste Dauer bleiben die Minuten unbekannt. Die Zeit bezieht sich auf die HA-Zeitzone.

Beim Abhaken über die native Liste werden alle noch vorgesehenen Personen eingetragen, auch beim Abhaken in einer einzelnen Personenliste. Für abweichende Teilnehmer, Ideen ohne Zuordnung oder Minuten nimm die Karte. Eine persönliche Liste fügt beim Anlegen die jeweilige Person hinzu. Umbenennen, Entfernen, Pausieren und Rückgängigmachen bleiben in Obsidian.

| Aktion | Eingaben |
| --- | --- |
| `ourtime.add_idea` | `title`, optional `people`, `include`, `minutes`, `category`, `repeat`, `priority` und `wish` (JJJJ-MM-TT) |
| `ourtime.log_moment` | Wie oben ohne `repeat`, `priority` und `wish`, mindestens eine teilnehmende Person |
| `ourtime.suggest` | Optional `people`, `minutes`, `skip` mit voriger UID. Gibt `found`, `message` und bei Erfolg u. a. `uid`, `title`, `names`, `people` zurück |
| `ourtime.complete` | Aktuelle `uid`, optional tatsächliche `people`, `minutes`, `keep` für übrige Personen, `next_repeat` und `every` |
| `ourtime.refresh` | Daten sofort abrufen |

Für `priority` gibt es `someday`, `nice`, `heart` und `promised`. Mit `next_repeat` wählst du `none`, `completion`, `day`, `week` oder `month`. Für Kalenderintervalle ist `every` eine ganze Zahl von 1 bis 999. Ohne `next_repeat` bleibt der Rhythmus erhalten.

Verwende eindeutige Namen oder IDs für Personen und Gruppen. `category` ist eine Kategorie-ID. `include` fügt den Standardinitiator zur expliziten Auswahl hinzu. Die UID gilt nur für den aktuellen Stand. Bei einer alten UID bitte den Stand neu einlesen.

```yaml
action: ourtime.add_idea
data:
  title: Fahrrad fahren
  people: [Noa, Sam]
  include: false
  repeat: true
  minutes: 30
```

```yaml
action: ourtime.suggest
data:
  people: [Sam]
  minutes: 15
response_variable: idee
```

## Optionale Erweiterungen

Die Beispiele stehen im Unterordner `examples` neben dieser Anleitung. Nur die jeweils gewünschten HA-Pakete in den Paketordner kopieren. Falls noch keine Pakete verwendet werden, füge die Zeile `packages` in den vorhandenen `homeassistant`-Abschnitt der `configuration.yaml` ein und erstelle `/config/packages/`. Vermeide doppelte YAML-Schlüssel. Prüfe die Konfiguration und starte Home Assistant neu.

```yaml
homeassistant:
  packages: !include_dir_named packages
```

- **iPhone** – In `ourtime_push.yaml` an beiden Stellen `notify.mobile_app_mein_iphone` durch deine Aktion ersetzen. Dann das Paket einbinden und `script.ourtime_vorschlag` ausführen. Die Nachricht lässt sich auf dem iPhone durch langes Drücken erweitern. *Zusammen erledigt* erscheint bei Schreibzugriff und zugeordneten Teilnehmern und gilt für alle ausstehenden Personen. *Andere Idee* liefert einen alternativen Hinweis. *Heute nicht* beendet die Anfrage. Gültig für zwei Stunden, bis zum Neustart oder bis zur nächsten Ausführung. Versand und Rückmeldung benötigen eine funktionierende Companion-Verbindung. Prüfe die Sichtbarkeit auf dem Sperrbildschirm.
- **Samstagsidee** – `ourtime_samstag.yaml` zusammen mit dem Push-Paket aktivieren, wenn du samstags um 10 Uhr bei offenen Ideen einen Hinweis möchtest. Uhrzeit und Bedingungen kannst du ändern. Ohne dieses Paket wird nichts automatisch versandt.
- **Assist** – `ourtime_assist.yaml` bei Bedarf mit dem lokalen Home-Assistant-Konversationsagenten nutzen. Probiere im Textchat „Was kann ich mit Sam machen?“ oder „Ich habe fünfzehn Minuten Zeit“. Mit Schreibzugriff funktionieren auch „Familienzeit merke Schach für Sam“ und „Familienzeit erlebt mit Noa für zehn Minuten Basteln“. Das letzte Beispiel erfasst ein spontanes Erlebnis. Abschlüsse bestehender Pläne erfolgen über Karte, Liste, Aktion oder Push. Jeder mit Zugriff auf diese Sprachsteuerung kann die aktivierten Befehle nutzen.
- **Pixoo64** – Den Inhalt von `pixoo.jinja` in ein vorhandenes Textfeld mit Template-Unterstützung übernehmen.
- **ESPHome und E-Paper** – Die Sensoren aus `esphome.yaml` in die Gerätekonfiguration mit bestehender HA-API einfügen. Passe Schrift, Position und Aktualisierung an dein Display an. Diese Datei, die Lovelace-Karte und das Jinja-Template gehören nicht in den HA-Paketordner.

## Synchronisation und Schutz der Daten

- Die Integration liest die Markdown-Dateien in `People`, `Groups`, `Categories`, `Activities` und `Journal`. Bei bekannten ETags lädt sie nur veränderte Dateien neu. Dateiinhalte werden für das Einlesen übertragen. In die Karte gelangen Titel, Teilnehmer und ausgewählte Metadaten. Freitext, Geburtstage, Bilder und Dateipfade werden dort nicht angezeigt.
- HA-Nutzer mit Zugriff auf die Entitäten können Familieninformationen einsehen. Die Personenauswahl ist ein Filter. Namen und Titel können in HA-Verlauf, Aktionsprotokollen, Sicherungen und Benachrichtigungen auftauchen. Schütze auch die HA-Konfiguration mit den Zugangsdaten.
- Schreibaktionen lesen zuerst erneut ein und erzeugen ausschließlich neue Dateien in `Activities` oder `Journal` mit `If-None-Match: *`. Bei Bedarf werden diese beiden Unterordner angelegt. Bestehende Dateien werden weder bearbeitet noch gelöscht. Halte die Nextcloud-Synchronisation aktuell. Gleichzeitige, noch nicht synchronisierte Abschlüsse in Obsidian und HA können doppelte Erlebnisse verursachen.
- Bei Ausfall der Nextcloud wartet HA auf die nächste erfolgreiche Abfrage. Es gibt keine Offline-Schreibwarteschlange. Prüfe nach einem Timeout vor einem erneuten Versuch den Verlauf in HA und Nextcloud.
- Bei Verbindungsfehlern prüfe WebDAV-Pfad, Zertifikat, App-Passwort und Ordnerfreigabe. Bei Formatfehlern prüfe auf fremde Markdown-Dateien, doppelte IDs oder Konfliktkopien in den fünf Ordnern. Pro Markdown-Datei gelten 2 MiB und 128 KiB für den YAML-Kopf.
- Bei fehlender Karte prüfe die Integration, lade das Frontend vollständig neu und kontrolliere, ob `/ourtime-static/ourtime-card.js` erreichbar ist. Die Integration registriert das Modul selbst. Fehlt es weiterhin, füge unter *Einstellungen → Dashboards → ⋮ → Ressourcen* einmalig `/ourtime-static/ourtime-card.js?v=0.1.3` als JavaScript-Modul hinzu und lade die Seite neu.
- Bei der Deinstallation zuerst optionale Pakete und Karten entfernen, die Integration löschen, dann den Komponentenordner entfernen und neu starten. Die erzeugten Markdown-Dateien bleiben erhalten.

## Weitere Informationen

- [Testbericht und Entwicklungsumgebung](TEST_RESULTS.md)
- [MIT-Lizenz](LICENSE)
- [HACS-Anforderungen für Integrationen](https://www.hacs.xyz/docs/publish/integration/)
- [Nextcloud und WebDAV](https://docs.nextcloud.com/server/latest/user_manual/en/files/access_webdav.html)
- [Home-Assistant-Pakete](https://www.home-assistant.io/docs/configuration/packages/)
- [Companion und interaktive Benachrichtigungen](https://companion.home-assistant.io/docs/notifications/actionable-notifications/)
