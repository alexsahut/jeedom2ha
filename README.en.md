# Jeedom2HA

[Version française](README.md)

**Find your Jeedom devices in Home Assistant, without reconfiguring them by hand.**

Jeedom2HA is a Jeedom plugin that publishes your Jeedom devices to Home Assistant through an MQTT broker (the message server shared with Home Assistant), using automatic discovery (*MQTT Discovery*). Jeedom remains the engine that runs your scenarios (Jeedom automations) and your commands (Jeedom data points and actions); Home Assistant becomes an additional interface to see and control your home.

## What is it for?

- Your Jeedom devices appear in Home Assistant as native devices, placed in the same rooms.
- States flow continuously from Jeedom to Home Assistant.
- Lights (state, brightness) and shutters (open/closed, position) report their real state as soon as the Jeedom device has an information command (a command that supplies a value); without one, Home Assistant shows an assumed state. Notable limits: a shutter with a binary state and a slider does not report its position, and the position is never inverted. Details are in the « Limites » (Limits) section of the [documentation](docs/en_US/index.md#limits-real-state-of-lights-and-shutters).
- Gates and garage doors with a numeric state become cover entities (open, close, real state). Before sending a toggle, the plugin re-reads the state in Jeedom and refuses the order if the gate is already in the requested position or moving towards it. If the state is « arrêté » (stopped) or unknown, the order is sent and the Jeedom logic decides the movement. Details are in the « Portails et portes de garage » (Gates and garage doors) section of the [documentation](docs/en_US/index.md#portails-et-portes-de-garage-gates-and-garage-doors).
- Watering valves and taps (Homebridge state / open / close types) become valves (open, close, real state), one per zone. Details are in the « Vannes d'arrosage » (Watering valves) section of the [documentation](docs/en_US/index.md#vannes-darrosage-irrigation-valves).
- Locks (state, lock, unlock) become locks (real state, never assumed). Whether they are exposed to Assist remains your choice in Home Assistant. Details are in the « Serrures » (Locks) section of the [documentation](docs/en_US/index.md#serrures-locks).
- Thermostats show the temperature, the setpoint, the mode (heating or off), the preset and whether heating is in progress, and can be controlled (setpoint, off, presets). Locking is a separate switch. Details are in the « Thermostats » section of the [documentation](docs/en_US/index.md#thermostats).
- You control these devices from Home Assistant, and Jeedom carries out the order.
- For each device, the plugin states whether it will be published in Home Assistant and, if not, why, with a pointer on how to fix it.
- You stay in control: you can exclude a device or a room, or force the type of a device.

## Prerequisites

- Jeedom version **4.5 or higher**.
- A **Debian 12** system.
- An **MQTT broker** reachable from Jeedom: the MQTT Manager plugin (recommended) or an external broker (Mosquitto, for example).
- **Home Assistant** with the **MQTT** integration running and automatic discovery (*discovery*) enabled.

## Installation in brief

The plugin is in beta and is not yet available on the Jeedom Market: it is installed from GitHub.

1. Install the plugin from the GitHub archive, following [Installing from GitHub (beta)](docs/en_US/installation-github.md).
2. On the plugin page, start the installation of the dependencies and wait for the operation to finish.
3. Enter and save the MQTT broker connection, then start (or restart) the daemon (background process).
4. In Home Assistant, open **Paramètres → Appareils et services → MQTT** (Settings → Devices & services → MQTT): your devices appear.

## Installing from GitHub (beta)

The installation is done from a GitHub archive. For now, the `main` branch is the reference; the `beta` branch will only become the reference once it is released. The full procedure is here: [docs/en_US/installation-github.md](docs/en_US/installation-github.md).

## Detailed documentation

The complete guide (configuration, reading the screen, reasons for non-publication, troubleshooting) is here: [docs/en_US/index.md](docs/en_US/index.md). The version history is in the [changelog](docs/en_US/changelog.md), and the newer beta changes are in the [beta changelog](docs/en_US/changelog_beta.md).

## A problem, a question?

Open a ticket on the project's [Issues](https://github.com/alexsahut/jeedom2ha/issues) page, attaching if possible an extract of the `jeedom2ha` log (Jeedom → Analyse → Logs (Jeedom → Analysis → Logs)).

## Licence

This plugin is published under [AGPL-3.0-or-later](LICENSE). Author: Alexandre SAHUT.

The Market `licence` field stays `AGPL` in `plugin_info/info.json`, the expected string validated by the Market; it designates this AGPL-3.0-or-later licence.
