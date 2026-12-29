# Changelog — jeedom2ha

>**NOTE**
>
>If there is no information about an update, it means that it only concerns documentation, a translation or minor fixes.

---

# On publication — v1.3.0 — First version distributed through the GitHub source

- First version distributed through the GitHub source of Jeedom. Debian 12 and Jeedom 4.5 are the minimum required
- Redesigned interface: the state of the house can be read at a glance, an « À faire » (To do) list shows what needs an action, and a tree with search gives access to each room and each device
- You can see why a device is not published, and you can exclude a whole room from the plugin page
- Scenarios (Jeedom automations) on demand, in a dedicated tab: those already published stay published, a new scenario is only published if you ask for it. A disabled scenario keeps its button in Home Assistant, greyed out
- Motorised gates and doors: they appear as cover entities, with their actual state, and no longer as simple buttons. An « État » (State) sensor also shows when they are stopped midway
- Shutters: Home Assistant now only offers the open, close and stop buttons that have a command in Jeedom. Adjustable sun blinds open and close with their own buttons
- Locks and irrigation valves: they appear as real locks and real valves, with their actual state
- Thermostats: the measured temperature is shown in Home Assistant; the setpoint, the mode and the lock are adjusted there
- Alarms: the actual state is shown, and arming in home, away or night mode starts the alarm mode you matched to it in the Homebridge plugin. A disarm code is possible; Home Assistant sends it in plain text to the MQTT broker, which must therefore be protected
- Jeedom modes (for example « auto » or « manu » (manual)) are published as a choice list. A device with several On and Off commands now uses those linked to its state
- Optional, unchecked by default: a « Santé de Jeedom » (Jeedom health) device shows the state of the daemons (background processes), the number of available updates, the number of messages and the Jeedom version
- Connection to the broker: if the daemon is stopped, the button in the configuration starts it by itself. Jeedom requires 45 seconds between two starts: a countdown says so, and « Démon redémarré » (Daemon restarted) is only ticked when it is true
- After an update from 1.2.0, check your automations: the entities of gates, motorised doors, locks and valves may have changed identifier in Home Assistant. Displayed names now follow those of Jeedom, except the ones you chose yourself

# 2026-10-11 — v1.2.0 — New room-based interface and rewritten documentation

- New main page: a health banner (Bridge, MQTT, « Dernière synchro » (Last sync), « Dernière opération » (Last operation)), the « Actions Home Assistant » (Home Assistant actions) area and one card per room (plus a « Sans pièce » (No room) card)
- Per-room configuration: the window of a room lists its devices, states for each one whether it will be published in Home Assistant and, if not, why, using the words shown on screen
- Command table with four columns (« Commande » (Command), « Type Jeedom » (Jeedom type), « Override HA » (HA override), « Diagnostic » (Diagnostic)): the Home Assistant type of a command is chosen directly, with an instant check
- New buttons « Exclure » (Exclude), « Forcer » (Force) (with a preview before writing) and « Revenir au mode automatique » (Back to automatic mode), per device and per Home Assistant entity; « Appliquer » (Apply) to publish a pending setting; each greyed-out button explains why in a tooltip
- « Republier » (Republish) and « Supprimer puis recréer » (Delete then recreate) available for the whole fleet, a room or a device, with confirmation and a warning
- « Rescanner la topologie Jeedom » (Rescan the Jeedom topology) directly on the main page
- Counters at the top of a room window
- Removal of the former global fleet summary, of the « Diagnostic » (Diagnostic) button and of the tab on the device sheet: their content now lives in the per-room configuration
- User documentation rewritten to describe this screen, with the list of causes why a device is not published

# 2026-09-27 — v0.3.0

- The plugin is now intended for Debian 11 and 12
- The plugin version is readable (0.3.0), and the daemon (background process) reports it in its log when it starts

# March 2026 — first versions

- Reading of your Jeedom devices with their rooms, and publishing to Home Assistant of lights (simple and variable), shutters and plugs
- Configuration of the connection to the MQTT broker (automatic detection of MQTT Manager or manual entry, TLS encryption) and display of the connection status
- Continuous sending of Jeedom states to Home Assistant, and control from Home Assistant with confirmation of the actual state
- Availability of the bridge and of the devices shown in Home Assistant
- Exclusions per plugin, per room and per device, and a choice of publishing policy (confidently recognised devices, or confidently and probably recognised devices)
- Duplicate commands of the same generic type (generic type: the Jeedom command role that marks what a command does): handled without creating duplicates
- First coverage diagnostic screen with suggested fixes (replaced since by the per-room configuration)
- New plugin icon and rewritten documentation
