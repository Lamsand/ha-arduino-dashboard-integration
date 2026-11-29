# HA Arduino Dashboard Integration

> **Work in progress:** This integration is under active development and is not feature-complete. Expect changes and missing functionality.

Home Assistant companion integration for [ha-arduino-dashboard](https://github.com/Lamsand/ha-arduino-dashboard), by [Lamsand](https://github.com/Lamsand).

## Project goal

The long-term goal is for this integration to handle all MQTT communication behind the scenes for the Arduino dashboard. Home Assistant users should be able to configure their entities and apps in Home Assistant instead of having to manage the MQTT details themselves.

That goal is not reached yet. The integration currently supports only the apps listed below; the other apps in the Arduino dashboard are not integrated with Home Assistant yet.

## App support status

| Arduino dashboard app | Integration status |
| --- | --- |
| Basics | Included |
| Car | Included |
| Energy | Included |
| Lights | Included |
| Relays | Included |
| EVCC | Not integrated yet |
| Heat pump | Not integrated yet |
| Mower | Not integrated yet |
| Music | Not integrated yet |
| Ventilation | Not integrated yet |
| Waste | Not integrated yet |

“Included” means the app can currently be enabled and configured through this Home Assistant integration. It does not mean every possible feature of that Arduino app is supported.

## Requirements

- Home Assistant
- The MQTT integration configured and connected to an MQTT broker
- An Arduino running [ha-arduino-dashboard](https://github.com/Lamsand/ha-arduino-dashboard)

## Installation

### Marketplace

1. Open **Marketplace** in Home Assistant.
2. Add `Lamsand/ha-arduino-dashboard-integration` as a custom repository with category **Integration**.
3. Install **HA Arduino Dashboard** and restart Home Assistant.
4. Go to **Settings → Devices & services → Add integration**.
5. Search for **HA Arduino Dashboard** and add it.

### Manual

1. Copy `custom_components/ha_arduino_dashboard` into the `custom_components` directory of your Home Assistant configuration.
2. Restart Home Assistant.
3. Add **HA Arduino Dashboard** from **Settings → Devices & services**.

## Configuration

Open the integration options and enable the apps you want to use. Entity selections are optional; select only the entities you want the integration to publish.

### Basics

The Basics app is always enabled and requires no configuration. It publishes the local time in `HH:MM` format to `home/time` at the start of every minute. It also publishes `5s` to `home/interval` every five seconds and `30s` every thirty seconds, aligned to the clock boundaries. At the 30-second boundaries, both values are published in sequence. The app also exposes a Connection sensor that shows whether the Arduino dashboard has checked in recently. It is on when the dashboard has been online within the last 15 seconds, and off otherwise.

### Car

| Home Assistant option | MQTT topic |
| --- | --- |
| Battery / fuel | `car/battery` |
| Range | `car/cruisingRange` |
| Charging power | `car/chargingPower` |
| Target charge | `car/targetCharge` |

### Energy

| Home Assistant option | MQTT topic |
| --- | --- |
| PV production | `energy/currentProduction` |
| Smart meter | `energy/currentImport` |
| Total consumption | `energy/currentConsumption` |

Sensor values are published at startup and when they change. These messages are retained. Entities in `unknown` or `unavailable` state are skipped.

### Lights

Enable the Lights app, then configure up to six light entities. Each light uses
`lights/lampX` for its switch command and retained state, where `X` is its slot
number from 1 to 6. Send `Switch` to toggle it. For dimmable lights, send a
brightness percentage (`0`-`100`) to `lights/lampX/br`; brightness changes are
published to `lights/lampX`. Turn on its **Lamp X on-off** switch entity on the
Lights device to disable brightness commands and instead publish its `on`/`off`
state to `lights/lampX`.
Whenever the integration starts or its configuration changes, it publishes
retained configuration states for all six slots: `lights/lampX/enabled` is
`on` only when the Lights app is enabled and an entity is selected, and
`lights/lampX/on-off` reflects that slot's on/off-only setting.
Each lamp name is available as a text entity on the Lights device, so it can be
changed without reopening the integration options. Names default to `Default`
until set, and are published as retained strings to `lights/lampX/name`.
Each lamp also has an image selector, defaulting to `Globe lamp`, with options
`Christmas lights`, `Globe lamp`, `Moonlamp`, `Philips Hue`, and
`Custom (Arduino code defined)`. Selected images are published as retained
strings to `lights/lampX/image`; the custom option publishes `Custom`.
Each lamp also has a **Custom image string** text entity. A non-empty value is
published to `lights/lampX/image/custom`. The Arduino code must implement the
logic to choose and display this custom image. Changing a name, on-off setting,
image, or custom image string publishes only that value and does not reload the
integration.

### Relays

Enable the Relays app, then configure up to six switch entities. Each relay uses
`relays/relayX` for its switch command and retained state, where `X` is its slot
number from 1 to 6. Send `Switch` to toggle it. Relay state changes are published
as `on` or `off`; relays do not support brightness or the Lights on/off-only
setting. On startup, `relays/relayX/enabled` reports whether the app and slot
are enabled and have an entity selected.

Each relay name can be changed through its name text entity and is published to
`relays/relayX/name`. Its image selector offers `Switch`, `Automation`, and
`Custom`; the selection is published to `relays/relayX/image`. Relay image
customization uses the **Custom image string** text entity and
`relays/relayX/image/custom`.

## Enabling and disabling apps

Car, Energy, Lights, and Relays can be enabled or disabled independently. Basics is always enabled. A disabled configurable app does not publish MQTT messages, and its Home Assistant device entry is removed when the integration reloads.

## Checking MQTT messages

In Home Assistant, open **Settings → Devices & services → MQTT → Listen to a topic**. Subscribe to `energy/#`, `car/#`, `lights/#`, or `relays/#` to inspect the integration's messages.

## Related projects

- Arduino dashboard: [Lamsand/ha-arduino-dashboard](https://github.com/Lamsand/ha-arduino-dashboard)
- Home Assistant integration: [Lamsand/ha-arduino-dashboard-integration](https://github.com/Lamsand/ha-arduino-dashboard-integration)
