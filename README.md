# Speed Checks – morning alerts for planned police speed checks

Store the published plan of police speed checks (e.g. from the Kladno municipal police) and get a heads-up on your phone in the morning of every day a check is planned. Notifications are delivered through [Notify Hub](https://github.com/mareksloser/ha-notify-hub), so who gets them and on which device is decided there.

## Features

- **Add a plan** with one action: paste a JSON list (e.g. converted by an AI from a news article). Duplicates are ignored, so pasting the same list twice is safe.
- **Morning notification** at a time you choose, listing every check planned for that day.
- **Calendar entity** showing the whole plan in the Home Assistant calendar.
- **Automatic cleanup**: entries older than 7 days are removed.

## Installation

**HACS:** HACS → three dots → *Custom repositories* → URL of this repository, category *Integration* → install → restart Home Assistant.

**Manual:** copy `custom_components/speed_checks` into `/config/custom_components/` and restart Home Assistant.

Then go to *Settings → Devices & services → Add integration → Měření rychlosti* and set the notification time (default 06:30) and the Notify Hub topic (default `mereni`). Both can be changed later under *Configure*.

Create the topic `mereni` in the Notify Hub panel to control who receives the alerts and with what priority. Until it exists, messages are delivered as the *General* topic.

Requires Home Assistant 2025.6 or newer and Notify Hub.

## Data format

```json
[
  {"date": "2026-12-01", "start": "07:30", "end": "08:15", "location": "Vrapice, u odborného učiliště"},
  {"date": "2026-12-02", "start": null, "end": null, "location": "Italská, kruhový objezd × Unhošťská"}
]
```

| Field | Required | |
|---|---|---|
| `date` | yes | `YYYY-MM-DD` |
| `start` | no | `HH:MM`; without it the check is shown as an all-day event |
| `end` | no | `HH:MM`; without it the event lasts 30 minutes |
| `location` | yes | free text, shown as-is in the notification and calendar |

### Prompt for the AI

> Convert this list of speed checks into a JSON array of objects `{"date": "YYYY-MM-DD", "start": "HH:MM" | null, "end": "HH:MM" | null, "location": "..."}`. One object per check, keep the location text verbatim, write times with a leading zero and in quotes. If the time is missing, use null. Return only the JSON.

## Usage

*Developer tools → Actions → Speed checks: Add* → paste the JSON from the AI into *Items*. The action returns `{added, total}`.

Or in YAML:

```yaml
action: speed_checks.add
data:
  items:
    - {date: "2026-12-01", start: "07:30", end: "08:15", location: "Vrapice, u odborného učiliště"}
```

> Quote the times in YAML. Unquoted `7:30` is read by YAML 1.1 as the number 450; the integration converts it back, but quotes are safer.

## Actions and entities

| | |
|---|---|
| `speed_checks.add` | add a list of checks (response: `added`, `total`) |
| `speed_checks.clear` | delete all stored checks |
| `speed_checks.send_today` | send today's notification right now (for testing) |
| `calendar.mereni_rychlosti` | the plan as a calendar |

The morning notification calls `notify_hub.send` with the configured topic and `tag: speed_checks`, for example:

```
🚓 Dnes se měří rychlost (2×)
čas neuveden – Italská, kruhový objezd × Unhošťská
13:00–13:30 – Doberská, úsek Vítězná × Kořenského
```

> The notification text and UI are currently in Czech.

## Development

```bash
python3 -m pytest tests/test_logic.py            # parsing and message logic, no Home Assistant needed
pip install pytest-homeassistant-custom-component
python3 -m pytest                                 # including integration tests against Home Assistant
```

## License

MIT