# Changelog — jeedom2ha (beta)

>**NOTE**
>
>If there is no information about an update, it means that it only concerns documentation, a translation or minor fixes.

---

# 2026-12-29 — Connection to the broker: « Vérifier le certificat » (Verify certificate) is ticked by default

- New installation: the box « Vérifier le certificat » (Verify certificate) is shown ticked, which is what the plugin applies. Before, it was shown unticked, and the first save turned the verification off without saying so. « Réinitialiser le formulaire » (Reset the form) also ticks it again.
- **If you use TLS, check this box** in the plugin configuration: it may have been unticked without your knowledge. The plugin cannot tell, so it does not change your setting. Leave it unticked if the certificate of the broker is self-signed.

---

# 2026-12-29 — First start: the guide really opens by itself

- On a Jeedom without any device, or with no device published yet, the start guide now opens by itself. Its step 4 is no longer « Fait » (Done) as long as nothing is published.
- It does not open if you excluded all your devices, nor during the first re-read that follows the start of the daemon.
- Without any device, the status bar says « Aucun équipement dans Jeedom » (No device in Jeedom) instead of « Rien à faire » (Nothing to do).

---

# 2026-12-29 — Configuration: the daemon really restarts, or the screen says so

- « Démon redémarré » (Daemon restarted) is only ticked if the daemon has really restarted and responds. Before, the tick could light up although Jeedom had refused to start it again.
- Jeedom requires 45 seconds between two starts of the daemon: the page waits, with a countdown, before stopping a running daemon.
- First setup: if the daemon is stopped, the button starts it by itself, then tests and saves.
- More accurate messages: « Le démon est arrêté » (The daemon is stopped) instead of a timeout; « Aucun broker MQTT détecté » (No MQTT broker detected) disappears once the settings are saved; the help of the host field gives `127.0.0.1` for a broker installed on the Jeedom machine.

---

# 2026-12-24 — Shutters: only the buttons that work are offered

- Home Assistant no longer offers « Ouvrir » (Open), « Fermer » (Close) or « Arrêter » (Stop) for a shutter that does not have the matching command (the order was refused); an adjustable sun blind (BSO) now opens and closes with its own buttons. Motorised gates and doors: unchanged.

---

# 2026-12-22 — Motorised gates and doors in toggle mode: « Ouvrir » (Open) and « Fermer » (Close) as in Homebridge

- For a motorised gate or door driven by a **toggle** (a single command that starts or reverses the movement), « Ouvrir » (Open) and « Fermer » (Close) now send the toggle **even when the state is « arrêté » (stopped) (253) or unknown**: the Jeedom logic (scenario (Jeedom automation) or virtual (software-defined device)) decides the movement, as with Homebridge. Before, the plugin refused these orders on its own.
- The plugin now only refuses the order that targets the position **already reached** or **already being reached** (for example « Ouvrir » (Open) on a gate that is open or opening). An order in the opposite direction of a movement is passed on: the Jeedom logic decides (stop or reversal, depending on the installation).
- The daemon (background process) writes a warning line when it passes on an order from a stopped or unknown state, and another one if the gate then moves in the opposite direction to the request. It never sends a second toggle on its own, and the 60-second lock against double presses remains in place.
- Unchanged: gates with direct open and close buttons, the absence of a Stop button, the published configuration and the « État » (State) sensor.

---

# 2026-11-23 — Alarms: displayed state and arming by mode

- The state of the Jeedom alarm is sent to Home Assistant: disarmed, armed (home, away or night), pending, triggered. If it cannot be read, it is shown as « inconnu » (unknown).
- « Armer (présent) » (Arm (home)), « Armer (absent) » (Arm (away)) and « Armer (nuit) » (Arm (night)) start the matching mode in the Homebridge plugin. If that mode is already the current mode of the disarmed alarm, the alarm is armed.
- No arming is accepted when the alarm is triggered or in its entry delay.
- New **disarm code**, optional, in the configuration. Please note: Home Assistant sends the code entered in plain text over the MQTT broker when disarming. Protect the broker as described in the section [Alarmes](index.md#alarms) (Alarms).

# 2026-11-23 — Scenario toggle: lightweight update

- When only the activation of one or more scenarios changes (for example a scenario that activates and deactivates another one), the periodic task no longer runs a full synchronisation: it only updates the availability of the related published buttons in Home Assistant, and the « Actif / Inactif » (Active / Inactive) state on the scenarios screen. The result is the same as with a full synchronisation. In any other case, or when in doubt, the full synchronisation takes place as before.

# 2026-11-19 — Jeedom health in Home Assistant (option)

- New checkbox **« Publier la santé de Jeedom »** (Publish Jeedom health) in the configuration, **unchecked by default**: it publishes a read-only « Santé de Jeedom » (Jeedom health) device, with the daemon state of each plugin that has one, the number of daemons running and stopped (an unreadable state counts as stopped), the number of available updates, the number of messages (never their text) and the core version.
- Read every 5 minutes, and only sent if it changes. Unchecking the box removes the device from Home Assistant. With the box unchecked, nothing changes in what is published.

---

# 2026-11-16 — Motorised gates and doors: « État » (State) sensor

- A motorised gate or door published as a **cover entity** (generic types of motorised gate or door, i.e. the Jeedom command roles that mark a command as a gate or door, with a numeric state) gains a **« État »** (State) sensor on the same device: it shows the five states of the barrier convention (`closed`, `closing`, `stopped`, `opening`, `open`), including the **stopped** state that Home Assistant cannot display for a cover entity. A value outside the table is not published.
- The sensor is read-only and follows the cover entity: there is no sensor if the cover entity is excluded, not published or retyped. The cover entity, its identifier, its discovery and its orders do not change.

---

# 2026-11-15 — Modes published as a choice list

- A Jeedom **mode** (a text information command set by several actions that each write a fixed value, for example `manu`, `auto` or `Absence` for a virtual water heater) is published to Home Assistant as a **choice list** (`select`): the choices are the exact values, the state follows the information (an unknown value gives an unknown state), and choosing an option runs the action that writes it.
- Recognised through the core « Mode » types (`MODE_STATE` / `MODE_SET_STATE`), through a « Liste » (List) action linked to the information, or through the actions linked to the information. When only one side is recognised, « Corriger le type » (Fix the type) completes the other: **« Mode (état) »** (Mode (state)) on the information, **« Mode (commande) »** (Mode (command)) on an action, never changing Jeedom's generic types.
- The list is **added** to the entities of the device: no existing entity, identifier or topic changes.

---

# 2026-11-15 — Switch: the right On / Off pair

- A device that carries **several On and Off commands** (for example a virtual water heater where one pair drives the relay and another one changes a mode): the Home Assistant switch now uses the pair **linked to the state** of the device, instead of the last one read. The link is set in Jeedom: for a virtual, « Commande information à mettre à jour » (Information command to update) of the action (or the information it writes); for another plugin, the linked state command of the action.
- If no pair is safely linked, the plugin does not guess: no switch, and the cause « plusieurs ordres On/Off — reliez à l’état, dans Jeedom, ceux qui pilotent l’appareil » (several On/Off commands — link to the state, in Jeedom, those that drive the device) is shown (banner « Ordres On/Off en double » (Duplicate On/Off commands)). The other entities of the device remain published.
- A device with a single On / Off pair does not change. Jeedom's generic types are never modified.

---

# 2026-11-14 — Interface redesign (front v3)

- **No more sentences on screen.** A state is read from its colour, its icon and its word; the explanation is in the tooltip, and « En savoir plus » (Learn more) leads to the documentation, rewritten screen by screen.
- **Status bar on one line**: Démon (Daemon), MQTT and Home Assistant indicators, « Relu HH:MM » (Re-read HH:MM), ✓ « Rien à faire » (Nothing to do) only after a successful re-read less than 24 h old (otherwise « Non vérifié » (Not checked)), « Appliquer (n) » (Apply (n)) button when settings are waiting, ⚙ for the configuration, « ⋯ » menu for the rest.
- **Home page**: the figure « publiés sur le total » (published out of the total), chips that filter the rooms, a single « À faire » (To do) list, compact room tiles.
- **Room and sheet**: a tree of the whole house with search, a clickable breadcrumb, a one-line cause with the button that fixes it.
- **« Corriger le type »** (Fix the type) opens over the page; **« Choisir ce qui est publié »** (Choose what is published) now has only one entry, with three-state checkboxes; the configuration only keeps the broker.
- **Scenarios on demand**, in a new « Scénarios » (Scenarios) tab: scenarios already published stay published, nothing disappears from Home Assistant; a scenario created later arrives **unpublished**, marked ✱, and is published from a switch, then « Appliquer » (Apply). On a new installation, no scenario is published before your choice.
- The getting-started guide only says « Fait » (Done) for what it has checked, and no longer comes back once finished.
- The published devices and their identifiers in Home Assistant do not change.

---

# 2026-11-14 — Work view: one tree, a shorter sheet

- The tree of the work view always contains the whole house; a card opens it on its room. The toggle « Cette pièce | Toute la maison » (This room | Whole house) disappears; the search filters the whole tree and the right panel says « n résultats » (n results).
- The breadcrumb `Maison › Niveau › Pièce` (House › Level › Room) is clickable and replaces the « Page principale » (Main page) and « Pièces » (Rooms) buttons. In the tree, the state of a device is read from its icon (the word in the tooltip).
- Device sheet: two-line header (the « ⋯ » menu on the right), a one-line band per cause with « Publier en <type> ▾ » (Publish as <type> ▾), a « Dans Home Assistant » (In Home Assistant) block with one line per entity (identifier to copy). « Toujours » (Always) is no longer greyed out on a published device. No extra request, no publication changed.

---

# 2026-11-13 — Thermostats: the Home Assistant card becomes usable

- A Jeedom thermostat (« Thermostat » plugin, or any device carrying the same generic types) shows in Home Assistant the measured temperature, the setpoint, the mode (heating or off), the current preset and whether the heating is running. Before, it appeared switched off, without temperature or setpoint.
- The setpoint is adjusted from Home Assistant (steps of 0.5, thermostat limits; a value outside the limits is refused). Stopping and resuming heating, as well as each thermostat mode (as presets, under their exact name), can be controlled. Stopping is recognised by the identifier of the stop order, never by its name.
- The thermostat lock becomes a « Verrouillage » (Lock) switch on the same device. A locked thermostat ignores all orders.
- The thermostat identifier does not change (`climate.jeedom2ha_<équipement>`); the lock switch is a new entity. The outdoor temperature is not taken over. Details in the « Thermostats » section of the documentation.

---

# 2026-11-12 — Scenarios: buttons that no longer disappear

- A disabled Jeedom scenario keeps its button in Home Assistant: the button is **greyed out** (unavailable) and a press is refused without running anything in Jeedom. Before, the button disappeared and came back depending on activations, which broke the automations and dashboards that referred to it. Only a scenario deleted from Jeedom loses its button.
- Every 5 minutes, the plugin re-evaluates, without restart or « Relire Jeedom » (Re-read Jeedom), the active or disabled state of scenarios and devices, and the exclusions; it only re-reads Jeedom if something has changed. The reason shown for an unpublished device thus follows the actual state (for example « désactivé » (disabled) instead of an outdated reason). Like « Relire Jeedom », this re-evaluation also applies pending settings. The task (`cron5`) can be disabled on the plugin page.
- The decision export shows the origin of the sync (`sync_origin`: startup, re-read or re-evaluation).

---

# 2026-11-12 — Locks: locks in Home Assistant

- A Jeedom lock (types `LOCK_STATE`, `LOCK_CLOSE`, `LOCK_OPEN`: state, lock, unlock) is published as a lock (`lock`) with its actual state (locked, unlocked, jammed), read the same way as the Homebridge plugin does. A state and at least one of the two actions are required; without a `LOCK_OPEN` action, no unlock is ever sent.
- The plugin does not set exposure to Assist: unlocking by voice remains a choice to make in Home Assistant.
- **Identifier change**: the binary sensor of class « serrure » (lock) (or a button on a lock action) is removed and replaced by `lock.jeedom2ha_<équipement>_<commande d'état>`. Remember to update the automations that used it. Details in the « Serrures » (Locks) section of the documentation.

---

# 2026-11-11 — Irrigation valves: valves in Home Assistant

- An irrigation valve, a tap or a generic Jeedom valve (Homebridge types `IRRIG_*`, `FAUCET_*`, `VALVE_*`: state, open, close) is published as a valve (`valve`) with its actual state, controllable by Assist. An irrigation controller with several zones gives one valve per zone.
- Without a complete trio (state, open and close), nothing changes. With several zones, each action must designate the state of its zone (« Valeur » (Value) field of the action in Jeedom), otherwise no valve is published.
- **Possible identifier change**: an entity that used a command of the trio (for example a button on the open action) is removed and replaced by the valve (`valve.jeedom2ha_<équipement>_<commande d'état>`). The other entities of the device stay the same. No position, timer or irrigation schedule. Details in the « Vannes d'arrosage » (Irrigation valves) section of the documentation.

---

# 2026-11-01 — Motorised gates and doors: cover entities in Home Assistant

- A Jeedom motorised gate or door (types `GB_TOGGLE`, or `GB_OPEN` and `GB_CLOSE`, with a numeric state `BARRIER_STATE` or `GARAGE_STATE`) is published as a cover entity (`cover`, class gate `gate` or garage door) with its actual state (open, closed, opening, closing), instead of a simple button. It becomes controllable by Assist.
- The toggle is only sent from the closed position (to open) or the open position (to close), after the state has been re-read in Jeedom; it is refused during a movement, when the gate is stopped, and after a toggle has already been sent until the expected movement is reported (after more than 60 seconds without movement, until a state change or a daemon restart). Commands « retenus » (retained) by the broker are never executed.
- **Identifier change**: the button `button.jeedom2ha_<id>` is removed and replaced by `cover.jeedom2ha_<id>`. Remember to update the automations that used the button. Details in the « Portails » (Gates) section of the documentation (what the plugin publishes).

---

# 2026-11-01 — The bridge appears under its name in Home Assistant

- Home Assistant now shows your devices as « Connectés via Jeedom (jeedom2ha) » (Connected via Jeedom (jeedom2ha)) instead of the MQTT broker address. The « Jeedom (jeedom2ha) » device has an entity « État du pont » (Bridge state) (« Connecté » (Connected) / « Déconnecté » (Disconnected)) that follows the daemon.
- No existing device or entity changes identifier; the bridge is not counted in any counter nor in the decision export.

---

# 2026-10-21 — Jeedom 4.5 minimum

- The plugin now requires **Jeedom 4.5 or higher** (Debian 12). Jeedom 4.4 is not planned for Debian 12, and the plugin daemon relies on the isolated Python environment managed by the core, which was absent from the first 4.4 versions.

---

# 2026-10-20 — Decision export: what the plugin decided, in a file

- The « ⋯ » menu on the main page offers « Télécharger l'export de décision… » (Download the decision export…): a JSON file that states, for each device, each command and each scenario, what the plugin decided (published or not, and why), based on the last synchronisation or the last « Publier » (Publish).
- The file only contains identifiers: no device, room, command or scenario name, no secret. It is reserved for the administrator.
- Read-only: nothing published in Home Assistant changes.

---

# 2026-10-19 — Exclude a room from the surface; configuration: checkbox plugins

- A whole room can be excluded (and included again) **from its card** (« ⋯ » menu) or **from the room detail**. The confirmation announces how many entities will leave Home Assistant (« 5 entités seront retirées de Home Assistant. » (5 entities will be removed from Home Assistant.)), then the plugin saves the exclusion and re-reads Jeedom right away, without a « À appliquer » (To apply) state. The card shows « Pièce exclue » (Room excluded). The room takes precedence over « Toujours » (Always); « Sans pièce » (No room) cannot be excluded; sub-rooms are not excluded along with their parent.
- In the plugin configuration, « Plugins exclus » (Excluded plugins) becomes a **checkbox list** of the plugins present in Jeedom (same setting, same format, nothing is lost: an excluded plugin that is absent from Jeedom stays checked as « (absent de Jeedom) » (absent from Jeedom)). The input field « Pièces exclues » (Excluded rooms) disappears in favour of a link to the plugin page; rooms already excluded are kept as they are.
- The daemon's aggregated route adds `present_in_ha` to each entity (a single field, no decision changed) so that the announced number of entities is exact. No other change to the daemon.

---

# 2026-10-19 — Exclusion cause displayed

- An « Exclu » (Excluded) device now says **why**: « par le plugin X » (by plugin X), « par la pièce » (by the room) or « individuelle » (individual), on its line in the work view tree; its full sentence and where to act are in its detail, with a button that opens the plugin configuration.
- The room detail adds an « Exclus : » (Excluded:) line (for example « 2 par le plugin X, 1 individuelle » (2 by plugin X, 1 individual)), and the room card a grey « N exclus » (N excluded) marker whose tooltip gives the same breakdown.
- This is not one more state, and a disabled device never shows an exclusion cause. The plugin name is read by the page in Jeedom.
- No change to the daemon, nor to what is published in Home Assistant. No extra request.

---

# 2026-10-19 — Work view: a card opens the room alone

- A click on a room card opens the work view on **that room alone**: it is immediately visible, even in a house with more than twenty rooms. The button « Toutes les pièces » (All rooms), at the top of the tree, widens it to the whole house while keeping your choice.
- From a chip, a gauge segment or a line of the filtered list, the view opens on all rooms, as before.
- The button that returns to the main page is now called « Page principale » (Main page). The page address keeps the scope (`seule:1`); « Précédent » (Back) keeps its three levels.
- No change to the daemon, nor to what is published in Home Assistant. No extra request.

---

# 2026-10-19 — Work view: the room tree and detail, without a window

- A click on a room card, on a chip or a gauge segment, or on a line of the filtered list opens a **work view** in the plugin page, instead of the former room window: the tree of rooms and their devices on the left (search, filters), the detail on the right.
- The room detail offers « Republier la pièce » (Republish the room), the « ⋯ » menu and the list « À traiter dans cette pièce » (To handle in this room) (blocked or pending devices, cause stated once, « Ouvrir les types génériques » (Open the generic types) or « Appliquer » (Apply)). The device detail brings back the state, the publishing setting, the command table and the actions already known.
- The configuration of a device is only read when you choose it; opening a room now only reads the figures already loaded by the main page.
- « Toutes les pièces » (All rooms) and the browser's « Précédent » (Back) button return to the main page as you left it; the page address keeps the selection.
- On a tablet, the tree becomes a « Pièces » (Rooms) drawer below a screen width of 980 pixels; the view adapts to rotation.
- No change to the daemon, nor to what is published in Home Assistant.

---

# 2026-10-19 — Main page: compact health bar, house gauge and room cards

- The blue banner disappears: a discreet help line with an « Aide » (Help) link replaces it.
- The health bar fits on one line and carries the actions: « Republier tout » (Republish all), « Relire Jeedom » (Re-read Jeedom) and a « ⋯ » menu that holds « Télécharger le diagnostic… » (Download the diagnostic…) and, in red, « Supprimer tout de Home Assistant… » (Delete everything from Home Assistant…).
- A block « publiés sur » (published out of) the total gives the state of the house from the first screen, with a gauge whose each segment filters the list of devices, across all rooms. « Actualiser » (Refresh) re-reads the figures; they are also re-read after each action and when returning to the tab.
- Room cards show their own gauge and markers (blocked, to apply, not read), the icon and colour chosen in Jeedom, and are grouped by parent object.
- No change to the daemon, nor to what is published in Home Assistant.

---

# 2026-10-18 — One state per device, unified words and reorganised room window

- Each device carries **a single state**, stated with the same word and the same colour in the badge, the line of its panel and the room counters: Publié (Published), À appliquer (To apply), Bloqué (Blocked), Exclu (Excluded), Désactivé (Disabled) or Rien à publier (Nothing to publish) (« Désactivé » (Disabled) takes precedence over « Exclu » (Excluded)). The former « partiel » (partial) state becomes the orange note « N bloquées » (N blocked) next to « Publié » (Published). See the page « Les états et les compteurs » (States and counters).
- The publishing setting is a three-position control: **Automatique (Automatic), Toujours (Always), Jamais (Never)** (it replaces « Exclure » (Exclude), « Forcer » (Force) and « Revenir au mode automatique » (Back to automatic mode)). « Appliquer » (Apply) only appears when a setting is waiting; « Republier » (Republish) and « Supprimer de Home Assistant… » (Delete from Home Assistant…) move into a « ⋯ » menu.
- The command table is grouped by entity (columns: Commande (Command), Dans Home Assistant (In Home Assistant), Type Jeedom (Jeedom type), Type HA (HA type)). The cause of a block is stated only once, with an « Ouvrir les types génériques » (Open the generic types) button. Commands with no Home Assistant equivalent are folded under the table and no longer count as defects.
- Only one device is expanded at a time, its header stays visible, and the window has only one scroll bar.
- Colours follow Jeedom's light and dark themes.
- Interface wording changes: « Bridge » becomes « Démon » (Daemon), « Rescanner la topologie Jeedom » (Rescan the Jeedom topology) becomes « Relire Jeedom » (Re-read Jeedom), « Override HA » (HA override) becomes « Type HA » (HA type). No change to the daemon, nor to what is published in Home Assistant.

---

# 2026-10-18 — Debian 12 only

- The plugin is now announced for Debian 12 only (Debian 11 is end of life).

---

# 2026-10-18 — AGPL-3.0-or-later licence

- From version 1.2.0, the plugin is published under AGPL-3.0-or-later. Earlier versions remain published under their original licence.

---

# 2026-10-12 — No more doubled name in Home Assistant

- When an entity carries exactly the name of its device (scenario buttons, single-entity devices), Home Assistant displayed the name twice (« X X »). The name is no longer doubled and the voice assistant finds the entity under its name. Only the displayed name changes: no entity identifier is modified.

---

# 2026-10-12 — Counters based on presence in Home Assistant and clearer actions

- A room's counters now state what is **really in Home Assistant**: devices and commands published, waiting to be applied, not supported (excluded or disabled devices are still counted separately). An expanded device also shows its own counters. See the page « Les compteurs » (Counters).
- The buttons state their scope: « Exclure l’équipement » (Exclude the device) / « Exclure cette entité » (Exclude this entity) (likewise for « Forcer » (Force) and « Revenir au mode automatique » (Back to automatic mode)). On a device that has only one entity, the entity buttons that did the same thing as the device buttons are no longer shown.
- « Supprimer puis recréer » (Delete then recreate) becomes « Supprimer de Home Assistant » (Delete from Home Assistant) (device, room, fleet): the action only deletes, it recreates nothing; the confirmation reminds that « Republier » (Republish) puts the device back. The behaviour has not changed.
- The « Override HA » (HA override) selector is disabled, with an explanation, on a command carried by several entities (the chosen type would only apply to the main entity of the device).
- The « Override HA » (HA override) list now only offers the types that can succeed for the command: a type that Home Assistant would always refuse (even with « Forcer » (Force)) is no longer offered, and the selector is greyed out, with an explanation, when no type remains (the normal route is then to specify the generic types in Jeedom).
- The health bar is also re-read when « Republier » (Republish) (or a room action) fails.
- Nothing published in Home Assistant changes: same topics, same `unique_id`, same payloads.

---

# 2026-10-12 — Jeedom names in Home Assistant and stable entity_id

- Each device takes the name of the Jeedom device, identical for all its entities (before, a device could carry the name of one of its commands). A single-entity device shows the device name; for a multi-entity device, the main entity (light, switch, shutter…) carries the device name and is shown under the device name, while the other entities carry the name of their command, shown after the device name.
- A rename in Jeedom reaches Home Assistant at the next rescan, daemon restart or « Republier » (Republish).
- New or recreated entities receive a stable technical `entity_id` (`<domaine>.jeedom2ha_…`): an entity that is deleted then recreated takes back its technical `entity_id`, and the automations, scripts and dashboards that cite it survive the recreation.
- The `entity_id` values already present in Home Assistant do not change. The displayed names of devices and entities that are not customised are updated at the next rescan; names and rooms that you chose by hand in Home Assistant are kept.

---

# 2026-10-11 — Display of a command published by a secondary entity

- A state command carried both by a refused main entity and by an already published secondary entity (for example a binary sensor) now shows « Sera publié : binary_sensor » (Will be published: binary_sensor) and is counted as « prête » (ready) in the device summary and the room counters (previously « Ne sera pas publié » (Will not be published) and wrongly « bloquante » (blocking)). Display fix only: nothing published in Home Assistant changes.
- Cause « état sans ordre On/Off » (state without On/Off command) reworded for a device whose state is its only command: nothing to control; choose the `binary_sensor` type then « Forcer » (Force).

---

# 2026-10-11 — Disabled scenario: its button disappears from Home Assistant

- A disabled Jeedom scenario no longer has a button in Home Assistant: it is removed at the next rescan or daemon restart, and comes back with the same identifier when it is re-enabled.
- Scenario buttons that were already orphaned (disabled or deleted before this version) are removed at the first rescan.
- A scenario button no longer takes the availability or type of a device that would carry the same number: it only follows the state of the bridge.

---

# 2026-10-11 — New room-based interface and rewritten documentation

- New main page: a health banner (Bridge, MQTT, « Dernière synchro » (Last sync), « Dernière opération » (Last operation)), the « Actions Home Assistant » (Home Assistant actions) area and one card per room (plus a « Sans pièce » (No room) card)
- Per-room configuration: the window of a room lists its devices, states for each one whether it will be published in Home Assistant and, if not, why, using the words shown on screen
- Command table with four columns (« Commande » (Command), « Type Jeedom » (Jeedom type), « Override HA » (HA override), « Diagnostic » (Diagnostic)): the Home Assistant type of a command is chosen directly, with an instant check
- New buttons « Exclure » (Exclude), « Forcer » (Force) (with a preview before writing) and « Revenir au mode automatique » (Back to automatic mode), per device and per Home Assistant entity; « Appliquer » (Apply) to publish a pending setting; each greyed-out button explains why in a tooltip
- « Republier » (Republish) and « Supprimer puis recréer » (Delete then recreate) available for the whole fleet, a room or a device, with confirmation and a warning
- « Rescanner la topologie Jeedom » (Rescan the Jeedom topology) directly on the main page
- Counters at the top of a room window
- Removal of the former global fleet summary, of the « Diagnostic » (Diagnostic) button and of the tab on the device sheet: their content now lives in the per-room configuration
- User documentation rewritten to describe this screen, with the list of causes why a device is not published
