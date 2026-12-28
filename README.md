# ourTime for Home Assistant

[Deutsche Anleitung](README.de.md) · [Obsidian plugin](https://github.com/gickowtf/obsidian-ourtime)

Bring your ourTime ideas into Home Assistant. Filter the dashboard by person, group or available time, record a spontaneous moment, or finish a shared idea once for everyone who joined. Photos and journal notes stay in Obsidian.

The integration connects directly to an ourTime folder on Nextcloud over HTTPS WebDAV. It works while Obsidian is closed. No extra server or AI service is needed. The dashboard card is included and its controls are currently in German.

## Installation

This version targets Home Assistant 2026.12 and the schema used by ourTime for Obsidian 0.1.2. Create at least one profile in Obsidian and let Nextcloud sync the folder first.

- **HACS custom repository** — Open **HACS → ⋮ → Custom repositories**. Add `https://github.com/gickowtf/ha-ourtime` as an **Integration**. Find ourTime in HACS, download it and restart Home Assistant.
- **Manual installation** — Download the repository ZIP and extract it. Copy `custom_components/ourtime` to `/config/custom_components/ourtime` and restart Home Assistant.

## Connect your folder

1. Open **Settings → Devices & services → Add integration → ourTime**.
2. Enter your Nextcloud username, an app password and the full WebDAV URL of the folder containing `People/`, for example `https://cloud.example.org/remote.php/dav/files/demo/MyVault/ourTime/`. Use an account with access only to the shared ourTime folder when possible. The HTTPS certificate must be trusted by Home Assistant.
3. Check that the profiles and open ideas look right. Refresh the browser and add **ourTime** from the dashboard card picker. You can also add a manual card.

```yaml
type: custom:ourtime-card
```

If the card is missing, check that `/ourtime-static/ourtime-card.js` serves JavaScript. If it does, register `/ourtime-static/ourtime-card.js?v=0.1.0` once as a JavaScript module under **Settings → Dashboards → ⋮ → Resources** and reload the page.

## Recording shared activities

**The integration starts in read-only mode.** After checking your data and making a backup, open **Configure** to enable writing. You can choose a default initiator and whether they usually take part.

Checking off an idea in a native to-do list records all remaining participants, even when you use a personal list. Use the card to change who joined, enter actual minutes or keep an idea open for someone who was absent. Completing a recurring idea advances it to its next round.

- `todo.ourtime_family` and per-person lists show available ideas.
- `sensor.ourtime_board` supplies the dashboard. Sensors show open ideas, recent activity, weekly and monthly counts, recorded minutes and suggestions.
- Actions include `ourtime.add_idea`, `ourtime.log_moment`, `ourtime.suggest`, `ourtime.complete` and `ourtime.refresh`.

## Optional examples

The [examples folder](examples) contains [card configuration](examples/lovelace.yaml), [German Assist commands](examples/ourtime_assist.yaml), [actionable iPhone notifications](examples/ourtime_push.yaml), an optional [Saturday reminder](examples/ourtime_samstag.yaml), [ESPHome sensors](examples/esphome.yaml) and a [Pixoo display template](examples/pixoo.jinja). Replace the notification action in both places in the push script before enabling it. Enable only the Home Assistant packages you intend to use.

## Privacy and sync

Titles and names are visible to users who can access the corresponding Home Assistant entities. A card filter is a display preference. The integration reads Markdown files, leaves existing notes untouched and creates new files only in `Activities/` or `Journal/`. It checks the current state before writing. Simultaneous offline edits on another device may still lead to duplicate entries. Check the journal after any timeout before retrying.

[Configuration and action reference in German](README.de.md) · [Tests and development](TEST_RESULTS.md) · [MIT license](LICENSE)
