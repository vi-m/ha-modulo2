# Modulo 2 for Home Assistant

Custom integration that controls the Prêt à Pousser **Modulo 2** grow light
over Bluetooth Low Energy (BLE) from Home Assistant.

This older model appears to be sold today as the
[Helyo Light](https://pretapousser.com/collection/jardins-interieur/les-lampes-de-croissance/helyo-light/).
Compatibility with the Helyo has not been tested.

> Personal, unofficial project, not affiliated with Prêt à Pousser.
> The BLE protocol is not documented by the manufacturer: use at your own risk.

## Entities

Entity names and mode values are in French.

| Entity | Purpose | Default |
|---|---|---|
| `select.modulo2_mode` | Mode: `Faible` (low), `Printemps` (spring), `Été` (summer) | `Faible` |
| `time.modulo2_debut_programme` | Schedule start | 09:30 |
| `time.modulo2_fin_programme` | Schedule end | 18:30 |

## What you can do with it

Set the lamp's **mode**, **switch-on time** and **switch-off time** from Home
Assistant, on a dashboard or from any automation.

Dashboard card:

```yaml
type: entities
title: Modulo 2
entities:
  - select.modulo2_mode
  - time.modulo2_debut_programme
  - time.modulo2_fin_programme
```

### Follow the seasons

Runs at 21:00 and applies the next day's season.

```yaml
alias: Modulo2 - Seasonal mode
triggers:
  - trigger: time
    at: "21:00:00"
actions:
  - action: select.select_option
    target:
      entity_id: select.modulo2_mode
    data:
      option: >
        {% set m = (now() + timedelta(days=1)).month %}
        {{ 'Été' if m in [6, 7, 8] else 'Printemps' if m in [3, 4, 5, 9, 10] else 'Faible' }}
```

### Start later on days off

Runs at 21:00 to prepare the next day. Requires a
[Workday](https://www.home-assistant.io/integrations/workday/) sensor configured
with an **offset of 1** (tomorrow), named here `binary_sensor.workday_tomorrow`.

```yaml
alias: Modulo2 - Start time by day type
triggers:
  - trigger: time
    at: "21:00:00"
actions:
  - action: time.set_value
    target:
      entity_id: time.modulo2_debut_programme
    data:
      time: >
        {{ '08:30:00' if is_state('binary_sensor.workday_tomorrow', 'on') else '09:30:00' }}
```

## Requirements

- Home Assistant with the Bluetooth integration enabled
- A Bluetooth adapter or proxy that accepts connections, within range of the lamp
- The lamp powered on and not connected to the mobile app

## Deployment

### 1. Find the lamp's BLE address

Power the lamp and close the mobile app. In Home Assistant, open
**Settings > Devices & services > Bluetooth > Configure**, then the
advertisement monitor, and note the lamp's MAC address.

### 2. Copy the files

The target layout is:

```
/config/custom_components/modulo2/
├── __init__.py
├── manifest.json
├── select.py
└── time.py
```

Use any one of these:

- **Samba share add-on:** copy the `modulo2` folder into
  `config/custom_components/` from your computer.
- **File editor or Studio Code Server add-on:** create the folder and upload the
  four files.
- **SSH add-on**, from the root of this repository:

```bash
ssh hauser@homeassistant.local "mkdir -p /config/custom_components"
scp -r custom_components/modulo2 hauser@homeassistant.local:/config/custom_components/
```

### 3. Set the address

In both `select.py` **and** `time.py`, replace `AA:BB:CC:DD:EE:FF` with the
address from step 1.

### 4. Declare the platforms

Add to `configuration.yaml` (or a package). If `select:` or `time:` already
exists, add the `- platform: modulo2` line under it.

```yaml
select:
  - platform: modulo2

time:
  - platform: modulo2
```

### 5. Restart and check

1. In **Developer tools > YAML**, run **Check configuration**.
2. Restart Home Assistant (a YAML reload is not enough).
3. In **Developer tools > States**, filter on `modulo2`: the three entities
   should be listed.
4. Change the mode and check that the lamp reacts.

For debug logs, add this and restart:

```yaml
logger:
  logs:
    custom_components.modulo2: debug
```

### Updating

Copy the new files over the old ones, set the address again, then restart.

## Recommended automation

Resend the time, schedule and mode after a restart:

```yaml
alias: Sync Modulo2 on startup
triggers:
  - trigger: homeassistant
    event: start
actions:
  - delay:
      minutes: 3
  - action: time.set_value
    target:
      entity_id: time.modulo2_debut_programme
    data:
      time: "{{ states('time.modulo2_debut_programme') }}"
  - action: time.set_value
    target:
      entity_id: time.modulo2_fin_programme
    data:
      time: "{{ states('time.modulo2_fin_programme') }}"
  - action: select.select_option
    target:
      entity_id: select.modulo2_mode
    data:
      option: "{{ states('select.modulo2_mode') }}"
```

## BLE protocol

Characteristics share this pattern: `C9D9BFFx-324C-4B79-BBAF-8A473E6540EC`.

| x | Content | Format |
|---|---|---|
| `2` | Internal clock | uint32 little-endian, seconds since midnight |
| `5` | Mode | 1 byte: `0x00` Faible, `0x32` Printemps, `0x64` Été |
| `7`, `8` | Start (and mirror) | same as clock |
| `9`, `A` | End (and mirror) | same as clock |

## Limitations

- Nothing is read back from the lamp: Home Assistant shows the last known value.
- If the lamp is unreachable, schedule times are updated in Home Assistant only,
  and the mode is left unchanged. There is no automatic retry.
- The clock is only synced when a schedule time is written.
- Single device, hard-coded address, no UI configuration.

## Troubleshooting

"Modulo2 not found by the BLE scanner": check power and range, and close the
mobile app.
