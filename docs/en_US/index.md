# Jeedom2HA — Documentation

**jeedom2ha publishes your Jeedom devices to Home Assistant.** Jeedom remains the source: nothing is changed there. The plugin interface is available in French only; the French screen labels are kept below with English explanations.

> **New to the plugin?** Start with **[Getting started](premiers-pas.md)**: one page, from installation to your first device in Home Assistant.

The plugin screen has no help sentence: a status is read from its colour, its icon and its word, and each button has a tooltip. To read help, click (or tap) **ⓘ**, a dot or a badge: the bubble opens, with « En savoir plus » (Learn more) linking to the relevant section; a second click, Esc, or a click elsewhere closes it. This documentation is the « En savoir plus » (Learn more): one section per screen, using the words of the screen.

---

## Contents

1. [Getting started](premiers-pas.md) — one page to get going.
2. [Plugin overview and terms](#overview) — including [Good to know first](#good-to-know-first).
3. [State glossary](#state-glossary) — colour, icon, word.
4. [Requirements and installation](#requirements-and-installation) — and [Install from GitHub](installation-github.md).
5. [The screens](#the-screens), one per section:
   - [The status bar](#la-barre-détat-status-bar) · [The home page and chips](#the-home-page-and-chips) · [To do](#à-faire-to-do)
   - [The room and the card](#la-pièce-et-la-fiche-room-and-card) · [Fix the type](#-corriger-le-type--fix-the-type) · [Choose what is published](#-choisir-ce-qui-est-publié--choose-what-is-published) ([Exclude a room](#exclure-une-pièce-exclude-a-room))
   - [Scenarios](#-les-scénarios--scenarios) · [Configuration](#configuration) · [Check the installation](#-vérifier-linstallation--check-the-installation) · [The start guide](#-le-guide-de-démarrage--the-start-guide)
6. [What the plugin publishes, what it does not publish, and why](#what-the-plugin-publishes-what-it-does-not-publish-and-why)
   - [What the plugin can publish](#what-the-plugin-knows-how-to-publish) · [Limits](#limits-real-state-of-lights-and-shutters) · [Gates and garage doors](#portails-et-portes-de-garage-gates-and-garage-doors) · [Irrigation valves](#vannes-darrosage-irrigation-valves) · [Thermostats](#thermostats) · [Locks](#serrures-locks) · [Alarms](#alarms) · [Modes (choice lists)](#modes-listes-de-choix-choice-lists) · [Jeedom health](#-santé-de-jeedom--jeedom-health)
   - [Causes of blocking](#causes-of-blocking) · [Tips](#tips)
7. [States and counters](compteurs.md) — the detail of the figures (separate page).
8. [Troubleshooting](#troubleshooting)
9. [Appendices](#appendices)
   - [Rooms in Home Assistant](#appendix-rooms-in-home-assistant-suggested-area) · [Names and identifiers](#appendix-names-and-identifiers-in-home-assistant) · [Naming devices](#appendix-naming-devices)
   - [Duration of actions](#appendix-duration-of-actions) · [Changelog](changelog.md)

---

## Overview

A small plugin program, the **démon** (daemon: a background process), runs in the background: it reads your Jeedom installation, decides which devices may exist in Home Assistant, then publishes them there through the **broker MQTT** (the message server that Home Assistant also listens to). Home Assistant then discovers them on its own: this is MQTT discovery (*MQTT Discovery*).

The plugin's words, one word per thing, used everywhere on the screen and in this documentation:

| Word | What it refers to |
|---|---|
| **Publier** (Publish) / **Publié** (Published) | Make a device visible and usable in Home Assistant. |
| **Relire Jeedom** (Reread Jeedom) | Reread the whole Jeedom configuration, then update Home Assistant. The « Relu HH:MM » (Reread HH:MM) time in the status bar gives its date. |
| **Republier** (Republish) | Send to Home Assistant again what is already published, without rereading Jeedom (« Republier tout » (Republish all), « Republier la pièce » (Republish the room), « Republier » (Republish)). |
| **Appliquer** (Apply) | Send to Home Assistant a saved setting that is waiting. |
| **Exclure** (Exclude) / **Exclu** (Excluded) | Do not publish, by choice: a plugin, a room or a device. The reverse is called « Ne plus exclure » (Stop excluding). |
| **Automatique** (Automatic), **Toujours** (Always), **Jamais** (Never) | The publishing setting of a device or an entity: the plugin decides, publish even if the plugin hesitates, never publish. |
| **Réglage** (Setting) | A choice you make and the plugin keeps: the Home Assistant type of a command, or « Automatique » (Automatic), « Toujours » (Always) or « Jamais » (Never). A type you chose is shown as « Personnalisé » (Custom). |
| **Type générique** (Generic type) | The role of a command in Jeedom (for example « Lumière État » (Light state), « Lumière Bouton On » (Light button On)), column « Rôle dans Jeedom » (Role in Jeedom). A generic type is the Jeedom label that tells the plugin what a command is for; it is shared with Homebridge. The plugin never changes it. |
| **Type HA** (HA type) | What the command becomes in Home Assistant, always written in French with the technical term in brackets: « Lumière (light) » (Light (light)). |
| **Entité** (Entity) | A line in Home Assistant that you can control or read. One Jeedom device can provide several (for example a socket and its power consumption measurement). Its identifier looks like `light.jeedom2ha_142`. |
| **Pilotable** (Controllable) / **Lecture seule** (Read only) | Home Assistant can act on the entity (switch on, switch off, adjust…), or only display its state. |
| **Conseil** (Tip) | A published device that could do better (read-only when commands exist, for example). It is not a state. |
| **État** (State) | What the badge of a device says: Publié (Published), À appliquer (To apply), Bloqué (Blocked), Exclu (Excluded), Désactivé (Disabled) or Rien à publier (Nothing to publish). A device always has only one state (see the [state glossary](#state-glossary)). |
| **Pièce** (Room) | An object in your Jeedom tree (« objet » (object) in Jeedom, which groups devices by room; « zone » (area) in Home Assistant). Devices without a room are grouped under « Sans pièce » (No room). |
| **Maison** (Home) | Your whole installation. |
| **Démon** (Daemon) | The plugin's program that runs in the background. Its indicator is read in the status bar of the plugin page. |
| **Barre d'état** (Status bar) | The strip at the top of the plugin page: the Démon (Daemon), MQTT and Home Assistant dots, « Relu HH:MM » (Reread HH:MM), and the buttons « Appliquer (n) » (Apply (n)), « Relire Jeedom » (Reread Jeedom), ?, ⚙ and « ⋯ » (« Autres actions » (Other actions)). |

The plugin never changes your devices, your commands or your Jeedom types: the native Jeedom type (the generic type, shared with Homebridge) stays as it is, and if you also use this plugin, nothing changes for it. The screen reminds you of this with the message « Aucun impact Homebridge : cet écran ne modifie que la sortie Home Assistant de jeedom2ha. » (No Homebridge impact: this screen only changes the Home Assistant output of jeedom2ha.)

### Good to know first

Four rules that tend to surprise:

- **Only one jeedom2ha installation per MQTT broker.** A second installation connected to the same broker (a test box, a backup restored elsewhere) removes the scenario buttons of the first one, and the other way round. See [Connection to the MQTT broker](#connection-to-the-mqtt-broker).
- **Some words in a device name rule out a type** (« garage », « eau » (water), « portail » (gate) or « prise » (socket), for example, rule out the Light type): the device is then **Bloqué** (Blocked). See [Naming devices](#appendix-naming-devices).
- **The room in Home Assistant is fixed when the device is created**: moving the device later in Jeedom does not move it in Home Assistant. See [Rooms in Home Assistant](#appendix-rooms-in-home-assistant-suggested-area).
- **A Jeedom scenario (Jeedom automation) is published as a button only if you chose it.** Those already published before the update stay so; a new scenario arrives unpublished, marked ✱. See [Scenarios](#-les-scénarios--scenarios).

---

## State glossary

A state is always read with **one colour, one icon and one word**. The colour never carries the meaning alone; the definition is in the tooltip.

**The device** (badge on the card, tree icon, chips and tile marks) has only one state at a time:

| Word | Colour | Icon | What it means | What to do |
|---|---|---|---|---|
| **Publié** (Published) | green | ✓ in a circle | The device is present in Home Assistant. | Nothing. |
| **À appliquer** (To apply) | blue | clock | A setting is waiting to be sent, or the due publication has not happened yet. | « Appliquer » (Apply). |
| **Bloqué** (Blocked) | orange | warning triangle ⚠ | Nothing is in Home Assistant and at least one command is blocked by a fixable cause. | Read the cause strip of its card: see [Causes of blocking](#causes-of-blocking). |
| **Exclu** (Excluded) | grey | eye with a line through it | Set aside by choice: « Jamais » (Never), its room or its plugin. The cause is stated next to the word. | Nothing, it is a choice. |
| **Désactivé** (Disabled) | grey, italic | pause | Disabled in Jeedom. It takes precedence over « Exclu » (Excluded). | Re-enable it in Jeedom, if you wish. |
| **Rien à publier** (Nothing to publish) | grey | circle with a line through it | No command is publishable or blocked. | Nothing. |

On the home page, the last three are grouped in the chip **« exclus ou inactifs »** (excluded or inactive) (eye with a line through it). **Non lu** (Not read) (grey, hatched in the edge strip) is not a state: the figure for this device could not be read.

**Around the states**, with the same rule:

| Word | Colour | Icon | Where | What it means |
|---|---|---|---|---|
| **Conseil** (Tip) | blue | light bulb | « À faire » (To do), card | A published device could do better. It is not a state. |
| « 2 bloquées » (2 blocked) | orange | warning triangle ⚠ | card, tree | Some commands of a published device are blocked. It is not a state. |
| **Actif** (Active), **Connecté** (Connected), « Vu à 21:04 » (Seen at 21:04) | green dot | — | status bar | The daemon, the broker or Home Assistant responds. |
| **Non confirmé** (Not confirmed), « Inconnu » (Unknown) | grey dot, « ? » | — | status bar | Not checked yet; not a failure. |
| **Arrêté** (Stopped), **Déconnecté** (Disconnected) | red dot | — | status bar | Failure: actions towards Home Assistant are greyed out. |
| **Rien à faire** (Nothing to do) | green | ✓ | status bar, room | Everything is published and checked by a successful reread less than 24 h old. |
| **Non vérifié** (Not checked) | grey | ? | status bar | The plugin cannot confirm it: « Relire » (Reread) button. |
| **Aucun équipement dans Jeedom** (No device in Jeedom) | grey | empty box | status bar | Jeedom does not contain any device yet: create one with its generic types, then « Relire Jeedom » (Reread Jeedom). |
| **Nouveau** (New) | blue | ✱ | « Scénarios » (Scenarios) tab | Scenario that appeared since your last choice, not yet published. |
| **Inactif** (Inactive) | grey | pause | « Scénarios » (Scenarios) tab | Scenario disabled in Jeedom; published, its button is « Indisponible » (Unavailable). |

The details of the rules (priority between states, command categories, figures) are in [States and counters](compteurs.md).

---

## Requirements and installation

**Requirements**

- Jeedom version 4.5 or higher.
- A Debian 12 system.
- Python 3, which Jeedom manages for the plugin (if Python 3 cannot be found, Jeedom shows the message « Python3 introuvable pour le plugin » (Python3 not found for the plugin)).
- An MQTT broker: the **MQTT Manager** plugin (recommended) or an external broker (Mosquitto, for example).
- Home Assistant with the MQTT integration running and automatic discovery (*discovery*) enabled.

**Installation**

1. In Jeedom, add the plugin from the Github source, `stable` branch, following [Install from GitHub](installation-github.md). It is a free plugin, under the AGPL licence, distributed on GitHub.
2. Enable the plugin: the installation of the dependencies starts by itself. Wait until it is finished (followed in the `jeedom2ha_packages` log).
3. Open the plugin page: the [start guide](#-le-guide-de-démarrage--the-start-guide) takes you through to the first publication.

To remove the plugin, follow the order given in [Uninstalling](installation-github.md#uninstalling): Home Assistant first, then Jeedom.

---

## The screens

The plugin page (**Plugins › Communication › jeedom2ha**) contains, from top to bottom: the status bar, then two tabs, **« Équipements »** (Devices) (the home and its rooms) and **« Scénarios »** (Scenarios). Clicking a room opens the room and the card of its devices, on the same page.

<a id="la-barre-détat"></a>

### La barre d'état (Status bar)

<!-- CAPTURE: barre d'état -->
![Status bar: dots, « Relu » (Reread), « Appliquer (1) » (Apply (1)), « Relire Jeedom » (Reread Jeedom), ?, ⚙ and the ⋯ menu open](../fr_FR/images/barre-etat.png)

**On the left, the state.** Each dot is a coloured point and a word; the detail is in the tooltip.

| Dot | Green dot | Grey dot (« ? ») | Red dot |
|---|---|---|---|
| **Démon** (Daemon) | « Actif » (Active) | — | « Arrêté » (Stopped), « Erreur Jeedom » (Jeedom error), « Erreur de communication » (Communication error) |
| **MQTT** | « Connecté » (Connected) (the broker address is in the tooltip) | « Reconnexion... » (Reconnecting...), « Connexion... » (Connecting...), « Non configuré » (Not configured), « Inconnu » (Unknown) | « Déconnecté » (Disconnected) |
| **Home Assistant** | « Vu à 21:04 » (Seen at 21:04), or « Confirmé par vous » (Confirmed by you) after « Je l'ai vu » (I've seen it) | « Non confirmé » (Not confirmed): Home Assistant only signals itself when it starts; if it is already running, this is normal | — |

Then **« Relu 15:58 »** (Reread 15:58): the time of the last reread (« Relu le 12/11 » (Reread on 12/11) if it is not today, « Jamais relu » (Never reread) otherwise), its result in the tooltip. An orange dot appears only if the last operation failed (« Relecture échouée » (Reread failed), « Publication partielle » (Partial publication)…). Finally, **✓ « Rien à faire »** (Nothing to do) only if everything is published and a successful reread is less than 24 hours old; otherwise **? « Non vérifié »** (Not checked) with the **« Relire »** (Reread) button.

**On the right, the actions.**

| Button | What it does |
|---|---|
| **« Appliquer »** (Apply) followed by the number n (blue) | Visible only when n devices are « À appliquer » (To apply): sends their settings to Home Assistant, after a confirmation showing the count. Jeedom is not reread. |
| **« Relire Jeedom »** (Reread Jeedom) | Rereads all of Jeedom, then updates Home Assistant and applies the waiting settings. |
| **?** (« Aide » (Help)) | Opens this documentation. |
| **⚙** (« Configuration » (Configuration)) | Opens the [configuration](#configuration). |
| **« ⋯ »** (« Autres actions » (Other actions)) | **« Vérifier l'installation… »** (Check the installation…), **« Guide de démarrage »** (Start guide), **« Republier tout »** (Republish all), then, in red after a line, **« Supprimer tout de Home Assistant… »** (Delete everything from Home Assistant…). |

« Supprimer tout de Home Assistant… » (Delete everything from Home Assistant…) asks for a strong, count-based confirmation (« Supprimer tout de Home Assistant » (Delete everything from Home Assistant)): « L'historique, les tableaux de bord et les automatisations qui les utilisent seront touchés. » (History, dashboards and the automations that use them will be affected.) and « Rien n'est recréé automatiquement : utilisez « Republier tout » pour les remettre. Cette action ne s'annule pas. » (Nothing is recreated automatically: use « Republier tout » (Republish all) to put them back. This action cannot be undone.)

**Greyed-out buttons.** The actions towards Home Assistant (« Appliquer (n) » (Apply (n)), « Relire Jeedom » (Reread Jeedom), the « Republier » (Republish) buttons and « Supprimer de Home Assistant… » (Delete from Home Assistant…)) require an active daemon **and** a connected MQTT; otherwise they are greyed out and a line says why (« Démon arrêté — actions Home Assistant bloquées. » (Daemon stopped — Home Assistant actions blocked.), « MQTT déconnecté — actions Home Assistant bloquées. » (MQTT disconnected — Home Assistant actions blocked.)). They are also greyed out during a reread. The setting « Automatique | Toujours | Jamais » (Automatic | Always | Never) and the « Type HA » (HA type) stay active.

#### Relire Jeedom (Reread Jeedom) or Republier tout (Republish all)?

| I have… | Button | What happens |
|---|---|---|
| changed something in Jeedom (a device, a generic type, a name, a room) | **« Relire Jeedom »** (Reread Jeedom) | The plugin rereads Jeedom, publishes or removes what changed, and applies the waiting settings. |
| lost my devices in Home Assistant (broker restarted without memory, for example) | **« Republier tout »** (Republish all) | The plugin sends to Home Assistant again what is already published, without rereading Jeedom. |
| need to send back a single device or a single room | « Republier » (Republish) or « Republier la pièce » (Republish the room) (« ⋯ » menus) | Same as « Republier tout » (Republish all), for this scope. |

« Relire Jeedom » (Reread Jeedom) asks for a confirmation (« Le plugin relit vos équipements et met Home Assistant à jour. » (The plugin rereads your devices and updates Home Assistant.), then « Rien n'est supprimé sans que vous l'ayez exclu. » (Nothing is deleted unless you have excluded it).). The result appears on one line: « Relecture terminée. » (Reread finished.), « Relecture terminée avec avertissements. » (Reread finished with warnings.) or « Relecture échouée. » (Reread failed.).

You have nothing to start when a scenario or a device is enabled or disabled, or when an exclusion changes: every 5 minutes, the Jeedom cron5 task checks this and, only if something has changed, rereads Jeedom and updates Home Assistant. When only the activation of scenarios has changed, only the availability of their published buttons is updated, without rereading all of Jeedom; the result in Home Assistant, in the plugin's scenarios screen and in the decision export is the same.

### The home page and chips

<!-- CAPTURE: page principale du plugin -->
![Home page: status bar, tabs, home figure, chips, « À faire » (To do) and room tiles by level](../fr_FR/images/page-principale.png)

From top to bottom, under the status bar:

- **The tabs** « Équipements » (Devices) and « Scénarios » (Scenarios), each with its number (« publiés/total » (published/total), followed by ✱ if there are new ones).
- **The home figure**: « n / m publiés » (n / m published) (published out of the total), then **↻** (« Actualiser » (Refresh) the figures, the time of the last reading in the tooltip).
- **The edge strip**: one segment per state (published in green, to apply in blue, blocked in orange, excluded or inactive in grey, not read hatched); each segment gives its count in the tooltip.
- **The chips**: an icon, a number and a word. Chips at zero are not shown. **Each chip (and each segment of the edge strip) is a filter**: one click sets it, a second click or Esc removes it. « publiés » (published), « à appliquer » (to apply) and « exclus ou inactifs » (excluded or inactive) filter the tiles; « bloqués » (blocked) shows the [To do](#à-faire-to-do) list alone.
- **« Choisir ce qui est publié… »** (Choose what is published…), at the end of the chip line: see [Choose what is published](#-choisir-ce-qui-est-publié--choose-what-is-published).
- **The [To do](#à-faire-to-do) list**, absent when there is nothing to do.
- **The room tiles**, grouped by parent object.

<!-- CAPTURE: cartes de pièce -->
![Room tiles: icon, name, « n/t », non-zero marks and edge strip](../fr_FR/images/cartes-de-piece.png)

**A room tile** shows the icon and name of the room, « n/t » (published out of the total), and, only when they are not zero, its **marks**: an icon and a number (blocked, to apply, disabled, nothing to publish, not read, excluded), with the word in the tooltip. A 4 px strip at the bottom picks up the colours of the home. A click opens [the room](#la-pièce-et-la-fiche-room-and-card). The « ⋯ » menu, shown on hover, offers « Choisir ce qui est publié… » (Choose what is published…), « Republier la pièce » (Republish the room) and, after a line, « Exclure la pièce… » (Exclude the room…) (an excluded room shows the eye with a line through it instead of « n/t »). The « Sans pièce » (No room) tile groups the devices that have no room; it has no menu.

The figures are reread when the page opens, after each action and when returning to the browser tab; never in a loop. During an operation, « Opération en cours : ces chiffres peuvent changer » (Operation in progress: these figures may change); before the first reread, « Aucune synchronisation n'a encore eu lieu » (No synchronisation has taken place yet); if the reading fails, « Chiffres indisponibles » (Figures unavailable). A device whose figure could not be read is counted as « non lu » (not read). If no rooms containing devices are found, the page says « Aucune pièce avec équipement trouvée. » (No room with device found.) The detail of the figures is in [States and counters](compteurs.md#the-house-gauge).

### À faire (To do)

<!-- CAPTURE: à faire -->
![« bloqués » (blocked) chip active: the « À faire » (To do) list alone](../fr_FR/images/a-faire.png)

The **« À faire »** (To do) list gathers what needs you, one line per device: first the **bloqués** (blocked) (warning triangle ⚠, orange edge), then those with a **conseil** (tip) (light bulb, blue edge). Each line gives the name, the room, the cause in four words at most (the full sentence in the tooltip) and a single action: « Types génériques » (Generic types) (« Ouvrir les types génériques » (Open the generic types)), « Corriger le type… » (Fix the type…), « Publier quand même » (Publish anyway), « Ouvrir l'équipement dans Jeedom » (Open the device in Jeedom) or « Voir » (View). The name opens the device card. Beyond five lines, « Tout afficher » (Show all) unfolds the rest. The « bloqués » (blocked) chip shows this list alone.

### La pièce et la fiche (Room and card)

<!-- CAPTURE: vue de travail -->
![A room: breadcrumb, tree of the whole home with search, card of a published device](../fr_FR/images/vue-de-travail.png)

**The breadcrumb** `Maison › Niveau › Pièce` (Home › Level › Room), at the top: each level is clickable. **« Maison »** (Home) (or the browser's « Précédent » (Back)) returns to the home page as you left it. The address of the page keeps the chosen room and device; an old address ending in `seule:1` opens in the same way.

**A single tree.** The tree always contains **the whole home**, on the left, with a search (« Rechercher » (Search), ignoring accents) and the same chips as the home page. A room shows « n / t » and its non-zero markers; a device shows **just the icon of its state**, with the word in the tooltip. Below 980 pixels wide, the tree becomes a drawer, opened by the « Pièces » (Rooms) icon to the left of the breadcrumb. During a search, the right panel says « n résultats » (n results) (« Aucun résultat » (No results) otherwise); a device's tooltip adds, where relevant, the exclusion cause, « désactivé dans Jeedom » (disabled in Jeedom) or « Non lu » (Not read). Esc first closes an open menu or confirmation, never the room.

**A chosen room** shows its name, **« Republier la pièce »** (Republish the room) and its « ⋯ » menu (« Exclure la pièce… » (Exclude the room…), then « Supprimer de Home Assistant… » (Delete from Home Assistant…) in red), its counters, then **« À traiter dans cette pièce »** (To handle in this room) (its blocked devices and its « à appliquer » (to apply) ones) and « Conseils dans cette pièce » (Tips in this room). A healthy room shows ✓ « Rien à faire » (Nothing to do). For « Sans pièce » (No room): « Republication et suppression de pièce indisponibles pour les équipements sans pièce : utilisez les actions de chaque équipement. » (Republishing and deleting a room are unavailable for devices without a room: use the actions of each device.)

<!-- CAPTURE: détail d'un équipement -->
![Card of a blocked device: header, cause strip, « Dans Home Assistant » (In Home Assistant) and commands](../fr_FR/images/detail-equipement.png)

**The card of a device** is read when you choose it, and for this device only (« Chargement… » (Loading...); on failure, « Impossible de lire la configuration de cet équipement. » (Unable to read the configuration of this device.) or « Impossible de charger la configuration HA (démon indisponible). » (Unable to load the HA configuration (daemon unavailable).)). It has four blocks:

1. **The header**, stuck to the top when you scroll, on two lines.
   - Line 1: the name, the state badge, the setting **« Automatique | Toujours | Jamais »** (Automatic | Always | Never) (« Le plugin décide » (The plugin decides), « Publier même si le plugin hésite, maintenant ou plus tard » (Publish even if the plugin hesitates, now or later), « Ne jamais publier » (Never publish)), **« Appliquer »** (Apply) when the state is « À appliquer » (To apply), and the « ⋯ » menu: « Republier » (Republish), « Tout remettre en automatique… » (Set everything back to automatic…), « Ouvrir l'équipement dans Jeedom » (Open the device in Jeedom), « Détails techniques » (Technical details), then « Supprimer de Home Assistant… » (Delete from Home Assistant…) in red. « Toujours » (Always) is never greyed out on a published device: it protects it from a future decision of the plugin.
   - Line 2: the plugin, the number of commands and their detail (published, blocked, ignored), the « Jeedom » link and, for a published device, « Home Assistant » (where to find it, in the tooltip).
2. **The cause strip**, one line per cause, if any: a short label (« Sans type générique » (No generic type), « Type incertain » (Uncertain type), « Nom « lampe » ≠ type « prise » » (Name "lampe" ≠ type "prise")…), ⓘ (what happens and why), at most two buttons and **« En savoir plus »** (Learn more), which leads to [Causes of blocking](#causes-of-blocking). The main button states its consequence: « Publier en interrupteur » (Publish as switch) sets the device to « Toujours » (Always); its ▾ arrow offers the other possible types. The other buttons: « Types génériques » (Generic types), « Changer le type » (Change the type), « Renommer » (Rename), « Ouvrir dans Jeedom » (Open in Jeedom), « Configuration » (Configuration) (« Ouvrir la configuration du plugin » (Open the plugin configuration)) or « Republier » (Republish). A [tip](#tips) is read the same way, in blue. **The exclusion cause** replaces the strip when the state is « Exclu » (Excluded) (never for a « Désactivé » (Disabled) device): « Plugin exclu : X » (Plugin excluded: X), « Exclu par la pièce : toute la pièce est exclue » (Excluded by the room: the whole room is excluded), « Exclusion individuelle : réglage « Jamais » » (Individual exclusion: « Jamais » (Never) setting), « Exclusion individuelle : « Jamais » sur ses entités » (Individual exclusion: « Jamais » (Never) on its entities) or « Exclusion individuelle : réglage de l'équipement dans Jeedom » (Individual exclusion: device setting in Jeedom), with, for the plugin and the room, the « Choisir ce qui est publié » (Choose what is published) button. An arrow (« Voir la première commande bloquée » (View the first blocked command)) scrolls the table to it, under the first cause card; when each of its commands is blocked, there is nothing else to show and the link is absent.
3. **« Dans Home Assistant »** (In Home Assistant): one line per entity — the type in French, its name, **« Pilotable »** (Controllable) or **« Lecture seule »** (Read only), and its identifier (`light.jeedom2ha_142`) with a button to copy it. Beyond three entities, the next ones are folded (« + 2 autres » (+ 2 others)). Nothing published: **« Rien »** (Nothing); for a blocked device, a line « (aperçu) » (preview) shows what the button « Publier en » (Publish as) would publish.
4. **The command table**, grouped by entity.

<!-- CAPTURE: tableau des commandes -->
![Card of a power strip: tip, three entities in Home Assistant and commands grouped by entity](../fr_FR/images/tableau-des-commandes.png)

| Column | Content |
|---|---|
| **Commande** (Command) | The name of the command. |
| **Dans Home Assistant** (In Home Assistant) | « Publiée → Lumière (light) » (Published → Light (light)), « À appliquer → Capteur (sensor) » (To apply → Sensor (sensor)), « Bloquée » (Blocked) (the cause is in the strip), « Exclue » (Excluded) or « — » (—). |
| **Rôle dans Jeedom** (Role in Jeedom) | The generic type, in French; empty, « non renseigné » (not filled in). The plugin never changes it. |
| **Type HA** (HA type) | « Automatique » (Automatic) (the plugin chooses) or « Personnalisé : Lumière (light) » (Custom: Light (light)) (your choice). The word opens [Fix the type](#-corriger-le-type--fix-the-type). |

When the device has several entities, each has a header line with its own « Automatique | Toujours | Jamais » (Automatic | Always | Never). **Ignored** commands (with no equivalent in Home Assistant) are not lines: they are folded under the table.

**Publishing setting.** « Jamais » (Never) removes the device (or the entity) from Home Assistant; a confirmation asks for it if it was published. « Toujours » (Always) publishes even if the plugin hesitates, after a preview calculated by the daemon (« Toujours » (Always) would be refused if what it needs is missing). « Automatique » (Automatic) hands the decision to the plugin. In all three cases, the setting is saved and then **waits**: the device becomes « À appliquer » (To apply), and « Appliquer » (Apply) (card or status bar), « Republier » (Republish) or « Relire Jeedom » (Reread Jeedom) sends it. « Supprimer de Home Assistant… » (Delete from Home Assistant…) only removes: « Rien n'est recréé automatiquement : utilisez « Republier » pour remettre dans Home Assistant ce qui a été supprimé. » (Nothing is recreated automatically: use « Republier » (Republish) to put back in Home Assistant what was deleted.)

A network error appears on one line: « Erreur de communication avec le démon du plugin. » (Communication error with the plugin daemon.)

#### When a button is greyed out

A greyed-out button or position shows **its own reason** in a tooltip (hover over it). The possible reasons:

| Button | Reasons shown |
|---|---|
| Appliquer (Apply), Republier (Republish), Supprimer de Home Assistant… (Delete from Home Assistant…) (all scopes) and Relire Jeedom (Reread Jeedom) | See [the status bar](#la-barre-détat-status-bar) (daemon stopped, MQTT disconnected, reread in progress). The positions « Automatique » (Automatic), « Toujours » (Always) and « Jamais » (Never) are not concerned. |
| Jamais (Never) | « Cette entité ne se règle pas seule : réglez l’équipement entier. » (This entity cannot be set on its own: set the whole device.); « Équipement non éligible : l’action serait sans effet. » (Device not eligible: the action would have no effect.) |
| Toujours (Always) | « Déjà publiée : « Toujours » n’aurait pas d’effet. » (Already published: « Toujours » (Always) would have no effect.) (the entity is already in Home Assistant); « Aucun type Home Assistant identifié pour cette entité. » (No Home Assistant type identified for this entity.); « Type HA hors périmètre de ce plugin. » (HA type outside the scope of this plugin.); « Ce type Home Assistant est invalide pour cette entité. » (This Home Assistant type is invalid for this entity.); « Exclusion posée sur l’équipement : la retirer depuis l’équipement. » (Exclusion set on the device: remove it from the device.); « Cette entité ne se règle pas seule : réglez l’équipement entier. » (This entity cannot be set on its own: set the whole device.); « Équipement non éligible : l’action serait sans effet. » (Device not eligible: the action would have no effect.) |
| Automatique (Automatic) | « Aucun réglage de publication à retirer. » (No publishing setting to remove.); « Exclusion posée sur l’équipement : la retirer depuis l’équipement. » (Exclusion set on the device: remove it from the device.); « Cette entité ne se règle pas seule : réglez l’équipement entier. » (This entity cannot be set on its own: set the whole device.) |
| Republier (équipement) (Republish (device)) | « Équipement désactivé dans Jeedom : rien à republier. » (Device disabled in Jeedom: nothing to republish.); « Équipement exclu : rien à republier. » (Device excluded: nothing to republish.) (unless a setting is waiting) |
| Supprimer de Home Assistant… (équipement) (Delete from Home Assistant… (device)) | « Équipement non publié dans Home Assistant : rien à supprimer. » (Device not published in Home Assistant: nothing to delete.) This greyed state reflects the **actual** presence in Home Assistant, not the state badge: a device may show « À appliquer » (To apply) and have this entry greyed out until it has been published. |
| Republier (pièce) (Republish (room)) | « Aucun équipement à publier dans cette pièce. » (No device to publish in this room.) |
| Supprimer de Home Assistant… (pièce) (Delete from Home Assistant… (room)) | « Aucun équipement publié dans cette pièce. » (No device published in this room.) (same logic: actual presence in Home Assistant) |

A position already chosen remains the current position of the control: it is not greyed out. A greyed-out button with no particular reason shows « Cette action est sans effet dans l’état courant. » (This action has no effect in the current state.)

« Cette entité ne se règle pas seule » (This entity cannot be set on its own): all its commands also serve another entity; « Automatique » (Automatic), « Toujours » (Always) and « Jamais » (Never) are greyed out for it, set the whole device. « Ce type Home Assistant est invalide pour cette entité » (This Home Assistant type is invalid for this entity): the device lacks what this type needs.
<a id="corriger-le-type"></a>

### « Corriger le type » (Fix the type)

<!-- CAPTURE: corriger le type -->
![« Corriger le type » (Fix the type): choice « Lumière (light) » (Light), before/after preview « Avant » (Before) / « Après » (After) and « ID modifié » (ID changed)](../fr_FR/images/corriger-le-type.png)

The plugin chooses the Home Assistant type on its own (« Automatique » (Automatic)). When it hesitates or gets it wrong, preferably correct it **in Jeedom** (the generic types, then « Relire Jeedom » (Reread Jeedom)); otherwise, here, for Home Assistant only.

The panel opens **over the page**, from the link in the « Type HA » (HA type) column, the « Corriger le type… » (Fix the type…) button, or the ▾ arrow of « Publier en » (Publish as). Esc or « Annuler » (Cancel) closes it without writing anything.

1. The title « Type dans Home Assistant de « Lampe Chevet » » (Type in Home Assistant of « Lampe Chevet » (bedside lamp)); below it, « Pour : » (For:) lists the commands of the entity: **the chosen type applies to the whole entity**. The « Types génériques » (Generic types) link, in the corner, leads to the lasting way of doing it.
2. **The choices**, under « Dans Home Assistant, cette entité est : » (In Home Assistant, this entity is:): « Automatique » (Automatic), then the possible types (« Lumière (light) » (Light), « Interrupteur (switch) » (Switch)…). The others are folded under « Types impossibles pour cet équipement (N) » (Types impossible for this device (N)).
3. **The « Avant » (Before) / « Après » (After) preview**, in entities. **« ID modifié »** (ID changed) (ⓘ) flags an identifier that changes: the automations that use the old one will need to be updated. If the plugin hesitates about this device, « Le type seul ne suffit pas » (The type alone is not enough) offers « Publier quand même » (Publish anyway), and the button becomes « Enregistrer et publier quand même » (Save and publish anyway).
4. **« Enregistrer et publier »** (Save and publish) saves the type and publishes the device. A banner states the result and offers « Annuler » (Cancel) for 10 seconds.

The « Type HA » (HA type) column then shows « Personnalisé : Lumière (light) » (Custom: Light). To go back to the plugin's choice, reopen the panel and choose « Automatique » (Automatic).

<a id="choisir-ce-qui-est-publié"></a>

### « Choisir ce qui est publié » (Choose what is published)

<!-- CAPTURE: choisir ce qui est publié -->
![« Choisir ce qui est publié » (Choose what is published): by room, one room expanded, one device unticked and the footer that counts](../fr_FR/images/choisir-ce-qui-est-publie.png)

A single place sets what is published: the button **« Choisir ce qui est publié… »** (Choose what is published…), at the end of the chips (also reached through step 3 of the guide, the « ⋯ » menu of a tile, and the link in the configuration). Nothing is written before the apply button.

- **The header**: **« Par pièce | Par plugin »** (By room | By plugin), the rule in a tooltip (« Un équipement est publié s'il n'est exclu ni lui-même, ni par sa pièce, ni par son plugin. » (A device is published unless it is excluded itself, by its room, or by its plugin.)), then **« En cas de doute »** (In case of doubt): **« Publier | Ne pas publier »** (Publish | Do not publish) for the devices that the plugin recognises with a slight doubt. A name that contradicts the types is not a doubt: it stays blocked.
- **Each group** has a three-state checkbox (ticked, unticked, mixed) and a counter `n/m` (not excluded out of the total). **« Non exclu » (Not excluded) does not mean « publié » (published)**: a device disabled in Jeedom, blocked, or with nothing to publish stays out of Home Assistant; the counter's tooltip says so (« dont 1 désactivé dans Jeedom » (including 1 disabled in Jeedom)).
- **The footer** counts live what will be removed from Home Assistant and what will come back into it. **The button** states what it will do: « Appliquer — retirer N entités » (Apply — remove N entities) (red), « Appliquer — publier N équipements » (Apply — publish N devices) (green)… « Annuler » (Cancel) closes without writing anything.

After the click, the plugin rereads Jeedom once, then a banner offers « Annuler » (Cancel) for 10 seconds. For a single device, « Jamais » (Never) in its sheet does the same; for a room, see below.

#### Exclure une pièce (Exclude a room)

A whole room is excluded **from its tile** (« ⋯ » menu, **« Exclure la pièce… »** (Exclude room…)) or **from the open room** (same entry in its « ⋯ » menu, before « Supprimer de Home Assistant… » (Remove from Home Assistant…)). Opening this menu does not open the room. The « Sans pièce » (No room) card has no menu: it cannot be excluded.

- **The confirmation is quantified.** « Exclure la pièce « Nom » de Home Assistant ? » (Exclude room « Name » from Home Assistant?) states the number of entities concerned: « 5 entités seront retirées de Home Assistant. » (5 entities will be removed from Home Assistant.), « 1 entité sera retirée… » (1 entity will be removed…) or « Aucune entité n'est publiée dans cette pièce. » (No entity is published in this room.). If the reading of states is not available, the confirmation says so (« Nombre d'entités inconnu : la lecture des états n'est pas disponible. » (Number of entities unknown: reading the states is not available.)) and remains possible. If settings are waiting to be applied, it adds « La relecture appliquera aussi les M réglages en attente de la maison. » (The reread will also apply the M settings pending for the house.). The « Exclure la pièce » (Exclude room) button is red, because it removes entities from Home Assistant; « Annuler » (Cancel), the cross and the Esc key close without writing anything.
- **The effect is immediate.** After confirmation, the plugin saves the exclusion, then starts **a full reread of Jeedom** (the same as « Relire Jeedom » (Reread Jeedom), without a second confirmation), then rereads the figures. Meanwhile, « Relire Jeedom » (Reread Jeedom) and the exclusion entries of all rooms are greyed out (« Une opération est déjà en cours. » (An operation is already in progress.)). If saving fails, nothing is reread or changed. If the reread fails, the exclusion stays saved and the message is followed by « Relancez « Relire Jeedom » pour retirer les entités. » (Run « Relire Jeedom » (Reread Jeedom) again to remove the entities.). Excluding a room that is already excluded changes nothing but still starts the reread.
- **The card** shows **« Pièce exclue »** (Room excluded) (crossed-out eye icon) in place of « n / t publiés » (n / t published); the edge and the marks remain, and « N pas encore retirés » (N not yet removed) is shown until the reread has removed all the devices. In the tree, the room's line carries the same note, and the open room shows « Pièce exclue : ses équipements ne sont pas publiés dans Home Assistant. » (Room excluded: its devices are not published in Home Assistant.) with the button **« Ne plus exclure la pièce… »** (Stop excluding the room…).
- **« Ne plus exclure la pièce… »** (Stop excluding the room…) asks for a confirmation without a number (« Ses équipements seront relus et publiés s'ils sont publiables. » (Its devices will be reread and published if they can be published.)); the button « Ne plus exclure » (Stop excluding) is not red, because nothing is removed.
- **The room overrides « Toujours »** (Always). Except for devices exposed to HomeKit (active), which are not set aside by the room, a device set to « Toujours » (Always) in an excluded room is not published: « Toujours » (Always) remains shown as the setting in place, but the greyed-out positions say « Pièce exclue : elle prime sur ce réglage. » (Room excluded: it overrides this setting.).
- **No cascading.** Only the chosen room is excluded, not its sub-rooms: exclude those too, one by one.

### « Les scénarios » (Scenarios)

<!-- CAPTURE: scénarios -->
![« Scénarios » (Scenarios) tab: chips, filters, suggestion, table and « Publier » (Publish) switches](../fr_FR/images/scenarios.png)

The **« Scénarios »** (Scenarios) tab lists the Jeedom scenarios (Jeedom automations) and says which of them have a button in Home Assistant. **Nothing is published without your choice**: scenarios already published before the update stay published, and new ones arrive unpublished, marked ✱.

- **Chips**: « Publiés » (Published), « Non publiés » (Not published), « Inactifs » (Inactive), ✱ « Nouveaux » (New) (appeared since your last choice). One click filters, a second click removes the filter. **Filters**: « Tous les groupes » (All groups), « Tous les modes » (All modes) (« Lancé à la main » (Launched manually), « Programmé » (Scheduled), « Déclenché » (Triggered)) and « Rechercher » (Search).
- **Columns**: the scenario and its group, the mode (« À la main » (Manual), « Programmé » (Scheduled), « Déclenché » (Triggered)), the state in « Jeedom » (« Actif » (Active) or « Inactif » (Inactive)), « Dans Home Assistant » (In Home Assistant) (the `button.…` identifier with its copy button; « Indisponible » (Unavailable) for a scenario that is published but inactive; ◷ « En attente de Home Assistant » (Waiting for Home Assistant) as long as the button has not yet followed your choice; « — » if it is not published), and the **« Publier »** (Publish) switch, usable even for an inactive scenario.
- **Prepare, then apply**: a switch that has been changed marks the row ◷ « À appliquer » (To apply). Tick several rows for « Publier (n) » (Publish (n)) or « Ne pas publier (n) » (Do not publish (n)). **« Appliquer (n) »** (Apply (n)) sends everything, then the plugin rereads Jeedom; « Annuler » (Cancel) forgets the changes. Removing buttons asks for confirmation: « Retirer n boutons de Home Assistant ? » (Remove n buttons from Home Assistant?). If some buttons could not be updated: « Choix enregistré · n boutons pas encore à jour dans Home Assistant · Réessayer » (Choice saved · n buttons not yet up to date in Home Assistant · Retry).
- **Suggestion**: « n scénarios lancés à la main → Publier ces n » (n scenarios launched manually → Publish these n) prepares the publication of the scenarios launched by hand; nothing is sent before « Appliquer » (Apply). It never suggests a scheduled or triggered scenario.
- **Empty list**: « Aucun scénario dans Jeedom » (No scenario in Jeedom); « Liste indisponible · Relire » (List unavailable · Reread) if the daemon (background process) does not supply the list.

A scenario that is published and then disabled keeps its button, greyed out in Home Assistant: pressing it does nothing. Only a scenario deleted from Jeedom loses its button.

### Configuration

<!-- CAPTURE: page de configuration -->
![Plugin configuration: connection to the MQTT broker, link « Choisir ce qui est publié » (Choose what is published) and « Avancé » (Advanced)](../fr_FR/images/configuration.png)

Configuration opens with **⚙** (« Configuration » (Configuration)) or, from the guide, with « Ouvrir la configuration MQTT » (Open the MQTT configuration). It only sets the broker and a few advanced settings; each explanation is in the ⓘ tooltip. « Retour à la page du plugin » (Back to the plugin page), at the top and bottom, returns to the page.

<a id="connexion-au-broker-mqtt"></a>

#### Connection to the MQTT broker

> **One jeedom2ha installation per MQTT broker.** A second installation connected to the same broker (test box, backup restored elsewhere) would remove the scenario buttons of the first one, and vice versa. Connect a test box to a different broker.

Enter the broker that Home Assistant already uses: « Hôte MQTT » (MQTT host) (address or name; `127.0.0.1` if the broker is installed on the Jeedom machine), « Port MQTT » (MQTT port) (1883 in general, 8883 with TLS), « Utilisateur MQTT » (MQTT user), « Mot de passe MQTT » (MQTT password) (empty: the current one is kept, « Mot de passe déjà configuré » (Password already configured) says so), « Activer TLS » (Enable TLS) and « Vérifier le certificat » (Verify certificate) (ticked by default, untick for a self-signed certificate). A banner says where the values come from (« MQTT Manager détecté — configuration pré-remplie » (MQTT Manager detected — configuration pre-filled), « Broker déjà configuré : les réglages enregistrés sont affichés ci-dessous. » (Broker already configured: the saved settings are shown below.)).

**« Tester, enregistrer et redémarrer le démon »** (Test, save and restart the daemon) is the only main button. Three ticks light up one after the other: « Connexion testée » (Connection tested), « Réglages enregistrés » (Settings saved), « Démon redémarré » (Daemon restarted). **If the test fails, nothing is saved** and the message says what to check (« Ce nom ou cette adresse ne répond pas. » (This name or address does not respond.), « Identifiant ou mot de passe refusé. » (Login or password refused.)…). « Tester seulement » (Test only) tries without saving anything. « Récupérer depuis MQTT Manager » (Retrieve from MQTT Manager) only appears if that plugin is active. Jeedom's « Sauvegarder » (Save) button also saves these fields, but without testing or restarting the daemon.

**The daemon starts by itself.** If it is stopped, the main button starts it, then tests, saves and restarts it. « Démon redémarré » (Daemon restarted) is only ticked if the daemon has really restarted and responds.

**A wait is normal.** Jeedom requires 45 seconds between two starts of a daemon. If the last one is too recent, a countdown is displayed (« Jeedom impose 45 s entre deux démarrages du démon : redémarrage dans N s » (Jeedom requires 45 s between two starts of the daemon: restarting in N s)) and the broker fields stay locked. Leave the page open: the daemon restarts at the end of the countdown. If it fails, the screen says what to do, and the button « Aller au bloc Démon » (Go to the Daemon block) lets you start it by hand.

<a id="ce-qui-est-publié-avancé"></a>

#### Ce qui est publié, « Avancé » (What is published, Advanced)

- The configuration does not set what is published: the link **« Choisir ce qui est publié »** (Choose what is published) (↗) opens the plugin page on the panel [Choisir ce qui est publié (Choose what is published)](#-choisir-ce-qui-est-publié--choose-what-is-published).
- **« Avancé »** (Advanced) (folded) contains « Réinitialiser le formulaire » (Reset the form), which empties the broker fields without saving anything.
- **« Santé de Jeedom »** (Jeedom health): the box « Publier la santé de Jeedom » (Publish Jeedom health) (unticked by default) publishes the device described in [Santé de Jeedom (Jeedom health)](#-santé-de-jeedom--jeedom-health).
- **« Alarme »** (Alarm): the optional « Code de désarmement » (Disarm code) field described in [Alarmes (Alarms)](#alarms).
- « cron5 désactivé : mises à jour manuelles » (cron5 disabled: manual updates) appears only if the cron5 task is unticked in the « Fonctionnalités » (Features) block of Jeedom: changes to activation and exclusion then wait for a « Relire Jeedom » (Reread Jeedom).

<a id="vérifier-linstallation"></a>

### « Vérifier l'installation » (Check the installation)

<!-- CAPTURE: vérifier l'installation -->
![« Vérifier l'installation » (Check the installation): five checks, « Pour le support » (For support) and « Avancé » (Advanced) expanded](../fr_FR/images/verifier-installation.png)

**« Vérifier l'installation… »** (Check the installation…) (« ⋯ » menu of the status bar) runs the checks in order, one line each: « Le démon tourne » (The daemon is running), « Le broker MQTT répond » (The MQTT broker responds), « Home Assistant sur le broker » (Home Assistant on the broker), « Dernière relecture réussie » (Last reread successful), then the blocked devices (« Aucun équipement bloqué » (No blocked device) or their number). Each line carries a word:

- **« OK »** (green): nothing to do;
- **« À corriger »** (To fix) (red): the list stops there, and the remedy button is offered;
- **« À vérifier »** (To check) (blue): a check for you to do yourself, the list continues. For Home Assistant, look whether it sees the device « Jeedom (jeedom2ha) », then **« Vu »** (Seen); otherwise **« Pas vu »** (Not seen) expands the three usual causes. « Non confirmé » (Not confirmed) is not an error;
- **« En attente »** (Pending) (grey): not yet checked, a « À corriger » (To fix) point comes before it.

**« Pour le support »** (For support): **« Diagnostic »** (Diagnostics) (⬇) downloads a file describing your installation, to attach to your message on the forum; the **« Pseudonymiser »** (Pseudonymise) box replaces your names with aliases and hides the broker address. **« Avancé »** (Advanced) (folded): « Télécharger l'export de décision » (Download the decision export) (identifiers only, for a detailed analysis by support) and « Journaux du plugin : » (Plugin logs:) `jeedom2ha`, `jeedom2ha_daemon`, `jeedom2ha_packages`.

<a id="le-guide-de-démarrage"></a>

### « Le guide de démarrage » (The start guide)

<!-- CAPTURE: guide de démarrage -->
![Start guide: four steps, one line each, with their status](../fr_FR/images/guide-demarrage.png)

As long as nothing has been published, the page shows **« Bienvenue dans jeedom2ha »** (Welcome to jeedom2ha) and four steps, one line each (number, title, status, button, ⓘ). A step is **« Fait »** (Done) only if its signal has been observed; otherwise **« À vérifier »** (To check) with a button, or « À corriger » (To fix) with the cause in the tooltip.

| Step | What is asked of you | « Fait » (Done) when |
|---|---|---|
| 1. « Connecter le broker » (Connect the broker) | « Ouvrir la configuration MQTT » (Open the MQTT configuration), then « Tester, enregistrer et redémarrer le démon » (Test, save and restart the daemon). | The daemon is running and the broker is connected. |
| 2. « Vérifier Home Assistant » (Check Home Assistant) | In Home Assistant: Settings › Devices & services › MQTT, the device « Jeedom (jeedom2ha) ». « Je l'ai vu » (I saw it) or « Je ne le vois pas » (I cannot see it) (three causes: MQTT integration missing, other broker, discovery disabled). | Home Assistant has reported itself, or you clicked « Je l'ai vu » (I saw it) (« Fait (vu par vous) » (Done (seen by you))). |
| 3. « Choisir ce qui est publié » (Choose what is published) | « Tout publier (recommandé) » (Publish everything (recommended)) or « Choisir… » (Choose…). The suggestion « n scénarios lancés à la main → Publier ces n » (n scenarios launched manually → Publish these n) also appears there. | At the first choice. |
| 4. « Publier les équipements » (Publish the devices) | « Publier dans Home Assistant » (Publish to Home Assistant). « Vérifier la publication » (Check the publication) if the result has not yet been observed (« Vérification en cours » (Check in progress)). | The publication is confirmed. |

At the end, a line: « C'est fait : vos équipements sont dans Home Assistant. » (Done: your devices are in Home Assistant.), with « Voir ma maison » (See my home). « Fermer » (Close) hides the guide; « Ne plus afficher ce guide » (Do not show this guide again) stops it from coming back. **Once the four steps are done, it does not come back on its own**; it remains in the « ⋯ » menu, « Guide de démarrage » (Start guide).

---

## What the plugin publishes, what it does not publish, and why

### What the plugin knows how to publish

The plugin publishes ten types of Home Assistant entities. The type is chosen from the generic types (the function a command plays, such as "light state" or "open/close") of the device's commands.

| Home Assistant type | What the plugin does with it |
|---|---|
| Lumière (light) (`light`) | Lights: switch on/off and brightness control, with the real state when Jeedom provides it (see [Limits: real state of lights and shutters](#limits-real-state-of-lights-and-shutters)). The colour is not carried over, and a light that only has colour commands is not supported. |
| Volet (shutter) (`cover`) | Shutters and blinds: open/close, stop and position where they exist, with the real state and position when Jeedom provides them. Gates and garage doors: opening and closing, with the real state (see [Gates and garage doors](#portails-et-portes-de-garage-gates-and-garage-doors)). |
| Interrupteur (switch) (`switch`) | Plugs and switches (energy On/Off commands, Jeedom's « interrupteur » (switch) and « ventilateur » (fan) families), as well as actionable presence devices (presence information + actions to activate and deactivate it). |
| Capteur (sensor) (`sensor`) | Numeric information. |
| Capteur binaire (binary sensor) (`binary_sensor`) | Binary information (open/closed, presence, smoke…). |
| Bouton (button) (`button`) | One-off actions with no value, and **Jeedom scenarios** (one button per scenario, greyed out when the scenario is disabled). |
| Thermostat (`climate`) | Thermostats: temperature, setpoint, mode, presets and heating in progress; setpoint, off and presets can be controlled (see [Thermostats](#thermostats)). |
| Alarme (alarm control panel) (`alarm_control_panel`) | Alarms: real state (disarmed, armed depending on mode, entry delay, triggered), arming by mode and disarming, optional disarm code (see [Alarmes (Alarms)](#alarms)). |
| Vanne (valve) (`valve`) | Irrigation valves and taps: open, close and real state, one valve per zone (see [Vannes d'arrosage (Irrigation valves)](#vannes-darrosage-irrigation-valves)). |
| Serrure (lock) (`lock`) | Locks: lock, unlock and real state (see [Serrures (Locks)](#serrures-locks)). |

The plugin does not publish devices without a recognised generic type: it then says so in the cause box of the device.

### Limits: real state of lights and shutters

The plugin reports the **real** state of a light or a shutter only if the Jeedom device has a matching **information command**. Without it, Home Assistant shows an **assumed** state: that of the last command sent, which may differ from reality.

| Device | Jeedom information command | What Home Assistant shows |
|---|---|---|
| Light | state (on/off) | the real on/off state |
| Dimmable light | state **and** brightness (or a numeric state, which then also gives the brightness) | the real state and the real brightness (0 to 100) |
| Dimmable light | binary state only, without brightness | the real state; the brightness remains assumed by Home Assistant |
| Dimmable light | brightness only, without state | the on/off state remains assumed: the plugin never deduces it from the brightness |
| Light without state command | none | assumed state |
| Shutter | open/closed state (binary) | real open or closed |
| Positionable shutter | numeric state (0 to 100) | real open/closed and position; an intermediate position shows « ouvert » (open) |
| Shutter with position slider | binary state only | real open/closed; the **position is not reported** (no numeric value to read) |
| Shutter without state command | none | assumed state |

Other limits to know about:

- **Buttons of a shutter:** Home Assistant only offers « Ouvrir » (Open), « Fermer » (Close) and « Arrêter » (Stop) if the matching Jeedom command exists. A shutter that only has a slider is controlled by its position. The buttons of an adjustable sun blind (BSO) are used when the shutter does not have the up/down pair.
- **No position inversion.** The plugin takes Jeedom's value as is (0 = closed, 100 = open). If a Jeedom plugin inverts this scale, the displayed position is inverted.
- **No intermediate state** such as « en ouverture » (opening), « en fermeture » (closing) or « arrêté » (stopped): only open and closed are reported.
- **Unreadable value or outside 0 to 100:** nothing is published, and Home Assistant keeps the last known value.
- **Removing an information command:** the plugin keeps the list of states that it has itself published (daemon file). At the next reread or republication, it clears the state stored by the broker for that channel, so that Home Assistant does not read it again.
- The colour of a light and the alarms are not concerned by this state reporting. Thermostats have their own reporting (see [Thermostats](#thermostats)).

### Portails et portes de garage (Gates and garage doors)

A Jeedom device that carries the « Portail ou garage » (Gate or garage) types is published as a **cover entity** (`cover`) of class **gate** (`gate`) or **garage door** (`garage`), instead of a simple button, only if it has a **numeric state** (« Portail (ouvrant) Etat » (Gate (opening) State) or « Garage (ouvrant) Etat » (Garage (opening) State)) and:

| Commands of the Jeedom device | What Home Assistant receives |
|---|---|
| a toggle button, with or without open and close buttons | a gate/garage door cover driven **by the toggle alone**, as in Homebridge: « Ouvrir » (Open) and « Fermer » (Close) send the toggle, unless the gate is **already** in the requested position or **on its way** to it. **From the stopped state or an unknown state, the order is passed on: Jeedom's logic decides** (scenario or virtual device—a software-defined Jeedom device). The open and close buttons are ignored (on a virtual device, they may only write the state, without actuating anything). |
| open **and** close buttons, without toggle | a gate/garage door cover whose « Ouvrir » (Open) and « Fermer » (Close) call these buttons, except towards the position already reached or being reached (« Ouvrir » (Open) refused if it is open or opening, « Fermer » (Close) if it is closed or closing) and except for an unknown state |

The class comes from the state command: « Garage (ouvrant) Etat » (Garage (opening) State) gives a garage door, « Portail (ouvrant) Etat » (Gate (opening) State) a gate. All the device's commands are taken over by the cover entity: there is no duplicate button or sensor, with one exception: the « État » (State) sensor described below.

The numeric state follows the « barrière » (barrier) convention (that of Z-Wave and of Jeedom's Homebridge plugin):

| Jeedom value | State in Home Assistant |
|---|---|
| 0 | closed |
| 252 | closing |
| 253 | stopped (Home Assistant shows « ouvert » (open), or « fermé » (closed) if it was closing) |
| 254 | opening |
| 255 | open |

**« État » (State) sensor.** Home Assistant has no « arrêté » (stopped) state for a cover entity. To see the five states, the cover entity is accompanied by a sensor named **« État »** (State), on the same device, which shows the translated value: `closed` (closed), `closing` (closing), `stopped` (stopped), `opening` (opening) or `open` (open), with the same table as the cover entity. A value outside the table is not published. This sensor is read-only: it sends no order. It only exists alongside a gate or garage door cover: if the cover entity is excluded, not published, or changes type through « Corriger le type » (Fix the type), the sensor is not published either. It is the only entity that reads a command already taken over by another entity; it is added without changing the cover entity (`sensor.jeedom2ha_<id>_<id de l'état>_barrier_state`).

Limits to know:

- **State reread before each toggle.** Just before sending the toggle, the plugin **rereads the state in Jeedom**; that value decides. The order is **refused** if the reread fails, or if the gate is already in the requested position or on its way to it (« Ouvrir » (Open) refused if it is open or opening, « Fermer » (Close) if it is closed or closing). Each refusal is written in the daemon log.
- **Order in the opposite direction of a movement** (« Ouvrir » (Open) while closing, « Fermer » (Close) while opening): the toggle is sent and **Jeedom's logic decides** (stop or reversal depending on the installation).
- **Gate stopped (253) or unknown state**: « Ouvrir » (Open) and « Fermer » (Close) are sent in both directions, **Jeedom's logic decides** the movement; the plugin relies on no memory of direction. The daemon then writes a warning line (`send_barrier_toggle_uncertain`) in its log. If the gate moves in the opposite direction to the request, a second line (`barrier_direction_mismatch`) reports it, without any action. **If your Jeedom logic has nothing to do in this case (for example no valid direction memory), the gate may not move: this is not a refusal by the plugin; the `command_executed` line of the log shows it.** The plugin never sends a second toggle on its own.
- **One toggle at a time.** After a toggle is sent (or after a failure to send it to Jeedom), any new toggle of the same device is refused until Jeedom reports **the expected movement**: opening or open after « Ouvrir » (Open), closing or closed after « Fermer » (Close) (or the stopped state, after an order sent during a movement). After an order sent from the stopped or unknown state, **any change of state** reported afterwards by Jeedom unblocks it, in either direction. Another value (an old value arriving late, an unreadable value) unblocks nothing. Two quick presses therefore send only one pulse.
- **No movement after 60 seconds**: the plugin considers that the toggle had no effect: orders remain refused (reason « sans effet » (no effect) in the log) until Jeedom reports a state different from the one read when sending, for example after an action from Jeedom or the remote control. This block is kept in memory by the daemon: a restart of the daemon lifts it.
- A refusal is **not queued**: when the state changes afterwards, nothing is sent; the order must be given again from Home Assistant.
- **Retained commands ignored**: an order kept by the MQTT broker (a « retenu » (retained) message) is never executed, for any device; the daemon writes it in its log.
- **No stop**: no « arrêt » (stop) generic type exists for a gate; Home Assistant shows no Stop button. **No position.**
- Without a state, or with a **binary** state (0/1), the device does not become a cover entity: it keeps its previous behaviour (button, or opening sensor of class « porte de garage » (garage door)).
- When switching from button to cover entity, the button disappears from Home Assistant and the cover entity appears with a new identifier (`cover.jeedom2ha_<id>` instead of `button.jeedom2ha_<id>`): the automations and dashboards that targeted the button need to be updated. Choosing the type « Bouton (button) » (Button) for a command of the device (see [Fix the type of a command](#-corriger-le-type--fix-the-type)) keeps the button.

### Vannes d'arrosage (Irrigation valves)

A Jeedom device that carries the valve types of the Homebridge plugin (« Arrosage » (Irrigation) `IRRIG_STATE` / `IRRIG_ON` / `IRRIG_OFF`, « Robinet » (Tap) `FAUCET_*`, « Vanne générique » (Generic valve) `VALVE_*`) is published with a **valve** (`valve`) per complete trio: one state information, one action to open, one action to close.

- **One valve per zone**: a two-zone timer (two trios) gives two valves. The actions are attached to their state through the « Valeur » (Value) field of the action in Jeedom (the linked state command).
  - A single trio in the family: the valve is published even if this field is empty; if it designates another command, no valve.
  - Several trios: **each** open and close action must designate the state of its zone (one open action and one close action per state). Otherwise, no valve for that family (the daemon log says so): the plugin never guesses which action drives which zone.
- **Incomplete trio, no valve**: without the state, without the open action or without the close action, or if the numbers of states and actions in the same family differ, no valve is published; the device keeps exactly what it had.
- **The valve replaces the entities that used its commands**: an entity previously published on a command of the trio (for example a button on the open action) is removed and replaced by the valve; remember to update the automations that used it. The other entities of the device (for example a measurement) remain published as before, with the same identifiers.
- **Real state**: 1 or any positive value open, 0 closed (inverted if the « Inverser » (Invert) option is ticked on the state command in Jeedom); any other value changes nothing in Home Assistant. No assumed state (`optimistic: false`).
- « eau » (water) class (`water`) for irrigation and the tap, no class for the generic valve. **No position, no timer, no irrigation schedule**: the durations (`VALVE_SET_DURATION`, `VALVE_REMAINING_DURATION`) are not carried over.
- Entity identifier: `valve.jeedom2ha_<équipement>_<commande d'état>`.

### Thermostats

A Jeedom device that carries the setpoint order `THERMOSTAT_SET_SETPOINT` (that of the « Thermostat » plugin) is published as a **thermostat** (`climate`). The plugin reads the other generic types of the thermostat; what is missing is simply not displayed, never invented.

| In Home Assistant | Jeedom command read | Detail |
|---|---|---|
| Measured temperature | `THERMOSTAT_TEMPERATURE` (info) | |
| Setpoint | `THERMOSTAT_SETPOINT` (info) | adjustable in steps of 0.5; limits taken from the setpoint order (« Min » (Min) and « Max » (Max)) |
| Mode: heat or off | `THERMOSTAT_MODE` (info) | « arrêt » (off) only if the mode is that of the thermostat's off order |
| Presets | `THERMOSTAT_SET_MODE` (actions) | one preset per mode of the thermostat, with its exact name |
| Heating in progress | `THERMOSTAT_STATE` (info) | « chauffe » (heating) (1) or « au repos » (at rest) (0); « arrêt » (off) when the thermostat is off |
| Lock | `THERMOSTAT_LOCK`, `THERMOSTAT_SET_LOCK`, `THERMOSTAT_SET_UNLOCK` | separate « Verrouillage » (Lock) switch on the same device |

- **Off or heat**: Home Assistant offers two modes, « chauffe » (heating) (`heat`) and « arrêt » (off) (`off`). The off order is recognised by its internal identifier in the « Thermostat » plugin (`off`), **never by its name**: you may rename it. A thermostat whose heating is cut because the setpoint is reached, or in night mode, stays in « chauffe » (heating) mode (and « au repos » (at rest)): only switching the thermostat off gives « arrêt » (off). Without an off order, only « chauffe » (heating) is offered.
- **Presets**: each mode of the thermostat (for example comfort or eco, depending on your configuration) becomes a preset, with its exact name (capitals and accents included). Choosing a preset sends the order for that mode. The displayed preset is « aucun » (none) when the thermostat follows a setpoint set by hand or when it is off. Without mode information (`THERMOSTAT_MODE`), neither mode, off nor preset is offered.
- **Setting the setpoint**: the value is rounded to the 0.5 step and sent to the setpoint order. A value outside the thermostat's limits is **refused** (nothing is sent, the daemon log says so), never brought back within the limits. As in Jeedom, setting a setpoint puts the thermostat in manual setpoint: the displayed preset becomes « aucun » (none).
- **Resuming heating from off**: choosing « chauffe » (heating) sends the current setpoint back to the thermostat, which resumes in manual setpoint. Choosing « chauffe » (heating) on a thermostat that is already heating sends nothing (the current mode is not overwritten).
- **Lock**: the « Verrouillage » (Lock) switch (configuration category) shows the state of the lock and controls it. **A locked thermostat ignores all orders** (setpoint, modes, off) without an error: if a setting has no effect, check this lock.
- **Not carried over**: the outdoor temperature (`THERMOSTAT_TEMPERATURE_OUTDOOR`, generally already published by its own probe) and the text status (`THERMOSTAT_STATE_NAME`).
- No assumed state (`optimistic: false`): Home Assistant shows what Jeedom reports. States are published as soon as the reread is done, then at each change.
- Identifiers: `climate.jeedom2ha_<équipement>` (unchanged) and `switch.jeedom2ha_<équipement>_<commande de verrou>` for the lock.

### Serrures (Locks)

A Jeedom device that carries the core « Serrure » (Lock) types (`LOCK_STATE` for the state, `LOCK_CLOSE` to lock, `LOCK_OPEN` to unlock) is published as a **lock** (`lock`) if it has **one** state and **at least one** of the two actions.

- **Real state only**, read as the Homebridge plugin does (parity with HomeKit):
  - general case: 1 (or `true`, `on`) **locked**, 0 (or `false`, `off`) **unlocked**;
  - devices of the `nuki` plugin: 0 locked, 1 unlocked, 2 **jammed** (blocked);
  - any other value changes nothing in Home Assistant. No assumed state (`optimistic: false`).
- **No lock** (the device keeps exactly what it had, for example a binary sensor of class « serrure » (lock) that is read-only) when: the state is missing, no action exists, there are several states or several actions of the same meaning, an action is linked (« Valeur » (Value) field) to a command other than the state, or the state reading is not established (`jeelink` plugin, whose state Homebridge reads according to the relayed device). The daemon log says why. The meaning is never deduced from a name.
- **Orders**: « Verrouiller » (Lock) sends `LOCK_CLOSE`, « Déverrouiller » (Unlock) sends `LOCK_OPEN`. Without a `LOCK_OPEN` action, no unlock order is ever sent. No code, no « ouvrir la porte » (open the door) order.
- **The lock replaces the entities that used its commands**: the binary sensor of class « serrure » (lock) (`binary_sensor`), or a button on `LOCK_OPEN` / `LOCK_CLOSE`, is removed and replaced by the lock, under a new identifier; remember to update the automations that used it. The other entities of the device remain published as before, with the same identifiers.
- **Assist and voice control**: the plugin never sets the exposure of entities to Assist. Exposing the lock to Assist, and therefore allowing it to be unlocked by voice, is a choice you make in Home Assistant (Settings > Voice assistants > Expose); no default value of the plugin exposes it.
- Entity identifier: `lock.jeedom2ha_<équipement>_<commande d'état>`.

### Modes (listes de choix) (Choice lists)

A Jeedom text information command whose value is set by **at least two actions**, each writing a different fixed value (for example a virtual water heater whose three actions write `manu`, `auto` and `Absence` in the « etat » information), is published as a **choice list** (`select`). The plugin recognises it, in this order:

1. the core « Mode » types: `MODE_STATE` for the information, `MODE_SET_STATE` for each action. As soon as an action is linked to the information, **only the linked actions** count (an unlinked « Rejouer » (Replay) or « Mode suivant » (Next mode) action is never a choice). The choice is the value that the action writes; an action linked only through the core « Valeur » (Value) linked state command, without a known written value, gives its **name** when the information is of text subtype: it is the plugin that writes this name into the information (Mode plugin, convention followed by Homebridge). If no action of the device is linked to the information, the choice is the **name** of the action (convention of the generic « Mode » type, also read by Homebridge); if an action is linked to the information without being a choice (typed otherwise, or already carried by another entity), the remaining unlinked actions do not become choices;
2. an action of sub-type « Liste » (List) linked to the info (linked status command): the choices are the **labels** (**libellés**) of its list (`valeur|libellé;…`); choosing a label sends its value, and the value read from the info (« 2.0 » (2.0) is the same as « 2 » (2)) is displayed by its label;
3. actions linked to the info: « Commande information à mettre à jour » (Status command to update) and « Valeur de l'information » (Info value) of the action or, for a virtual device (a device created in software inside Jeedom, not a physical one), the info that the action writes and its « Valeur » (Value).

- **Choices** : the exact values written, including case and spaces (`manu`, `auto`, `Absence`).
- **State** : the value of the info. A value that is not one of the choices gives an **unknown** state in Home Assistant, never an invented choice.
- **Command** : choosing an option in Home Assistant runs the action that writes it (a « Liste » (List) action receives the chosen value). Any other value is refused.
- **No list** when: fewer than two choices, two actions write the same value, or two « Liste » (List) actions target the same info. A linked action whose value is not fixed (calculation, `#…#`) is never a choice (a warning is written to the daemon log). (The daemon is the background process that runs jeedom2ha.)
- **Never duplicated**: if the info **or only one** of the actions is already carried by another entity of the device (a sensor that publishes the info, the command of a shutter, a light, a switch, a lock…), there is no list; the existing entity remains alone. Sensitive families never become a list: lock, alarm, siren, gate, valve, sprinkler, and the commands of shutters, lights, heating and thermostats.
- **Additions only**: the list is added to the entities of the device, without replacing or changing any of them. The switch, the sensors or the buttons keep their identifiers and their topics.
- **Manual route**: when only one side is recognised, « Corriger le type » (Fix type) completes the other, and the preview shows the list before saving. On a text information command whose actions already have the type `MODE_SET_STATE`, it offers **« Mode (état) »** (Mode (status)); on an action of a device whose info already carries `MODE_STATE` (or has received « Mode (état) » (Mode (status))), it offers **« Mode (commande) »** (Mode (command)), action by action (the list gains one choice per action). A command with no equivalent in Home Assistant keeps this link in the collapsed list of ignored commands (« Mode (état)… » (Mode (status))…, « Mode (commande)… » (Mode (command))…). When neither the info nor the actions are recognised, nothing is offered. This setting stays in the plugin: **Jeedom generic types (the role each command plays in Jeedom, such as a light state or an on/off command) are never modified** (they are also used by Homebridge and HomeKit).
- Entity identifier: `select.jeedom2ha_<équipement>_select_<info d'état>` (its own namespace: it cannot clash with that of a sensor).

<a id="alarmes"></a>

### Alarms

A Jeedom device that carries the state of an alarm (`ALARM_ENABLE_STATE` or `ALARM_STATE`, as binary) is published as an **alarm** (`alarm_control_panel`). The Jeedom « Alarme » (Alarm) plugin and a generic virtual device (`ALARM_ENABLE` / `ALARM_DISABLE`) are supported.

**State displayed in Home Assistant**, calculated in this order, as the Homebridge plugin does (parity with HomeKit):

| Condition | State |
|---|---|
| « Statut » (Status) (`ALARM_STATE`) equals 1 | **triggered** (`triggered`) |
| « Actif » (Active) (`ALARM_ENABLE_STATE`) equals 0 | **disarmed** (`disarmed`) |
| « Immédiat » (Immediate) of the « Alarme » (Alarm) plugin equals 1 (entry delay in progress) | **pending** (`pending`) |
| the label of « Mode » (Mode) (`ALARM_MODE`) is that of the HomeKit key « Présent » (Home) / « Absent » (Away) / « Nuit » (Night) | **armed (home)** `armed_home` / **armed (away)** `armed_away` / **armed (night)** `armed_night` |
| any other mode, or no HomeKit key | **armed (away)** `armed_away`, as in HomeKit |

- The mode label is compared without regard to upper or lower case or extra spaces.
- As long as « Actif » (Active) has never been read, or if it becomes unreadable, the state is **unknown** (`unknown`): nothing is invented, and a state shown previously is cleared. The same applies to a virtual device that only has « Statut » (Status): triggered when it equals 1, unknown otherwise. The exit delay has no signal in Jeedom: the « armement en cours » (arming in progress) state is never displayed.
- The state is published when Jeedom is re-read, on each change of one of these four pieces of information, when Home Assistant comes back and on reconnection to the broker.
- Changes to these pieces of information that arrive together (on arming, « Actif » (Active) changes just before « Mode » (Mode)) are grouped for a quarter of a second: Home Assistant receives the final state directly, without briefly showing the old mode.

**Arming and disarming.** The modes offered are those you associated with HomeKit in the Homebridge plugin (keys « Présent » (Home), « Absent » (Away) and « Nuit » (Night) of the alarm device, in the format « numéro de commande | libellé » (command number | label)). The plugin reads them without ever modifying them.

- « Armer (présent) » (Arm (home)), « Armer (absent) » (Arm (away)) and « Armer (nuit) » (Arm (night)) run the associated mode command (in the « Alarme » (Alarm) plugin, running a mode arms the alarm). A command is only kept if it belongs to the device and has the type « Mode alarme » (Alarm mode) (`ALARM_SET_MODE`); Home Assistant only offers the armings that are kept.
- If the requested mode is **already the current mode** of the disarmed alarm, Jeedom ignores the mode command (its « Mode » (Mode) info is already in the target state): the plugin then re-reads « Mode » (Mode) and « Actif » (Active) in Jeedom at the time of the command and sends the device's activation command (`ALARM_ARMED`, or `ALARM_ENABLE` for a virtual device), which arms it in this mode. Already armed in this mode: nothing is sent. If the re-reading of Mode or Active fails, the mode command is sent as usual. This case assumes a consistent configuration: the label of the HomeKit key must also be the name of the mode command; otherwise, the mode command is sent as usual.
- **No arming of a triggered alarm or one in entry delay.** Before any arming, the plugin re-reads « Statut » (Status) and « Immédiat » (Immediate) in Jeedom: if either equals 1, the command is refused (the « Alarme » (Alarm) plugin resets the trigger when the mode changes, so arming would cancel a triggered alarm without a code). If the re-reading fails or gives an empty or unreadable value, the command is also refused, as a safety measure; try again. **If the refusal keeps happening, check that « Statut » (Status) and « Immédiat » (Immediate) have a value (0) in Jeedom** (an info never written to, for example on a virtual device, stays empty). For the « Alarme » (Alarm) plugin, « Statut » (Status) is also found by its logical identifier (`state`); if it cannot be found, arming from Home Assistant is refused. There remains a short, unavoidable delay between this re-reading and sending the command: a trigger that happens exactly between the two is not seen. The refusal is logged (warning, without value or label) and Home Assistant keeps the real state already published. To stop a triggered alarm, disarm it (with the code if one is configured).
- Without any associated mode, « Armer (absent) » (Arm (away)) sends the device's arming command (`ALARM_ARMED`, or `ALARM_ENABLE` for a virtual device).
- « Désarmer » (Disarm) sends `ALARM_RELEASED` (« Alarme » (Alarm) plugin) or `ALARM_DISABLE` (virtual device).
- No assumed state: Home Assistant waits for the state re-read in Jeedom.

**Disarming code (optional).** In the [configuration](#configuration), « Alarme » (Alarm) block, the field **« Code de désarmement »** (Disarming code):

- the code has **4 to 8 digits** (numeric keypad in Home Assistant); leading and trailing spaces are removed. Any other code is refused with a message, and the code already saved does not change;
- with a code, Home Assistant asks for it to **disarm**; arming remains free. A wrong or missing code is refused, and the daemon log says so, without ever writing the code;
- **5 wrong codes in a row** for the same alarm block its disarming from Home Assistant for **5 minutes** (even with the right code); the counter restarts from zero at the first right code or at the end of the block;
- the code is saved encrypted and is never displayed again (« Code déjà configuré » (Code already configured) says so). It appears neither in the logs, nor in the configuration published to Home Assistant (the discovery only says « un code est demandé » (a code is required)), nor in the retained state of the alarm. **However, at the moment of disarming, Home Assistant sends the entered code in clear text, without retain, on the command topic** `jeedom2ha/<équipement>/alarm/set`: a client listening to this topic on the broker can read it;
- so protect the broker: **ACLs** so that only Home Assistant can publish on `jeedom2ha/+/alarm/set` (and other clients cannot subscribe to it), and **TLS** to encrypt exchanges with the broker;
- if the saved code can no longer be decrypted, the daemon refuses any disarming from Home Assistant (Home Assistant keeps asking for a code) and the plugin log reports it: enter the code again;
- empty field when saving: the current code is kept; **« Retirer le code »** (Remove the code) deletes it;
- the daemon reads the code **only when it starts**: **restart it** after saving or removing the code (the configuration page reminds you). Until it has restarted, the old setting applies: after a first code, the alarm can still be disarmed without a code.

- Entity identifier: `alarm_control_panel.jeedom2ha_<équipement>` (unchanged).

<a id="santé-de-jeedom"></a>

### « Santé de Jeedom » (Jeedom health)

Option of the [configuration](#configuration), **disabled by default**: the checkbox **« Publier la santé de Jeedom »** (Publish Jeedom health) publishes to Home Assistant a device **« Santé de Jeedom »** (Jeedom health), **read-only**, read from the Jeedom core. All its entities are diagnostic entities, with no possible command from Home Assistant.

| Entity | Value |
|---|---|
| a binary sensor « en marche » (running) (`running`) per active plugin that has its own daemon, named after the plugin | running if Jeedom says the daemon is started (« OK » in the plugin page), stopped otherwise, including when its state cannot be read (plugin in error). A plugin without a daemon produces none. jeedom2ha itself is not included: it is the « État du pont » (Bridge status) entity. |
| « Démons en service » (Daemons running) and « Démons arrêtés » (Daemons stopped) | the number of daemons running and stopped, among exactly the same plugins as the « en marche » (running) sensors above (same reading): their sum is the number of these sensors, for a summary « démons en service X/Y » (daemons running X/Y). A plugin whose state cannot be read counts as **stopped** (its « en marche » (running) sensor is off). With no active daemon plugin: 0 and 0. |
| « Mises à jour disponibles » (Updates available) | the number of updates reported by Jeedom |
| « Messages » (Messages) | the number of messages in the Jeedom message centre, **never their text** |
| « Version du cœur » (Core version) | the Jeedom version |

- **Rhythm**: read every 5 minutes by the cron5 task, sent to the daemon **only if a value changes**. Ticking or unticking the checkbox takes effect when the configuration is saved.
- **Unticking the checkbox removes the device** from Home Assistant (configurations and states deleted). With the checkbox unticked, nothing is read or published.
- **Robust**: a missing, old or faulty plugin does not block the reading or the rest of the plugin; its daemon is then shown as stopped. Jeedom 4.4, 4.5 and 4.6.
- **Unavailable** when the jeedom2ha daemon is stopped (same availability as the « État du pont » (Bridge status) entity).
- Outside the device: the device counts in no counter, and « Supprimer de Home Assistant » (Remove from Home Assistant) does not target it; only the checkbox publishes or removes it.
- Identifiers: `binary_sensor.jeedom2ha_system_daemon_<plugin>`, `sensor.jeedom2ha_system_daemons_running`, `sensor.jeedom2ha_system_daemons_stopped`, `sensor.jeedom2ha_system_updates`, `sensor.jeedom2ha_system_messages`, `sensor.jeedom2ha_system_core_version` (a clean namespace, distinct from that of devices and of scenarios (Jeedom automations)).

<a id="les-causes-de-blocage"></a>

### Causes of blocking

When commands are blocked, the device sheet shows a band per cause, with a short label (see [The room and the sheet](#la-pièce-et-la-fiche-room-and-card)); its « En savoir plus » (Learn more) link leads here. « Détails techniques » (Technical details) (menu « ⋯ ») repeats the long cause below (« 11 commandes bloquées : types génériques non configurés dans Jeedom » (11 commands blocked: generic types not configured in Jeedom)). The rows of the table only show « Bloquée » (Blocked).

Short labels of the bands: « Sans type générique » (No generic type), « Type incertain » (Uncertain type), « Types incompatibles » (Incompatible types), « Type en double » (Duplicate type), « Nom « lampe » ≠ type « prise » » (Name "lamp" ≠ type "socket") (or « Nom ≠ type » (Name ≠ type)), « État sans ordre » (Status without order), « Ordres On/Off en double » (Duplicate On/Off orders), « Type pas assez sûr » (Type not sure enough), « Aucun type possible » (No possible type), « Appareil non reconnu » (Device not recognised), « Commandes inutilisables » (Unusable commands), « Aucun ordre » (No order), « Pas d’état » (No status), « Envoi échoué » (Sending failed). A cause that the page does not know (newer daemon) is shown as « Cause inconnue » (Unknown cause).

Vocabulary: a **published** command is carried by at least one entity present in Home Assistant; **blocked** means it should be able to be but is not; **ignored** means it has no equivalent in Home Assistant (nothing to do, never a fault); **excluded** means it is left out by a setting. The causes are grouped here by what you can do about them.

**1. Possible fixes on the Jeedom side (generic types or device name)**

| Cause shown | What to do |
|---|---|
| type Home Assistant ambigu — précisez les types génériques dans Jeedom (ambiguous Home Assistant type — specify the generic types in Jeedom) | Specify the generic types of the commands in Jeedom (button « Ouvrir les types génériques » (Open generic types)), or choose the type here (« Corriger le type… » (Fix type…)). |
| types génériques en conflit — précisez-les dans Jeedom (conflicting generic types — specify them in Jeedom) | Same. |
| types génériques en double (duplicate generic types) | Two commands carry the same type: remove the duplicate. |
| un mot du nom de l’équipement écarte ce type (a word in the device name rules out this type) | The sheet says so plainly (« le nom dit « lampe », les types Jeedom disent « prise » » (the name says "lamp", the Jeedom types say "socket")), then: « Ce n’est pas un doute mais une contradiction : le réglage « En cas de doute » ne s’y applique pas, et le plugin ne publie pas cet équipement de lui-même. » (This is not a doubt but a contradiction: the « En cas de doute » (In case of doubt) setting does not apply to it, and the plugin does not publish this device on its own.) Main action **« Publier quand même »** (Publish anyway) (setting « Toujours » (Always), then « Appliquer » (Apply)); secondary action **« Renommer l’équipement dans Jeedom, puis Relire Jeedom »** (Rename the device in Jeedom, then Re-read Jeedom) (see [Naming device](#appendix-naming-devices)). Correcting the type is not enough for this cause. |
| état sans ordre On/Off — rien à piloter ; choisissez le type binary_sensor dans « Type HA », puis « Toujours » (status without On/Off order — nothing to control; choose the binary_sensor type in « Type HA » (HA type), then « Toujours » (Always)) | The device only has a status command, with no On/Off commands: there is nothing to control. With « Corriger le type… » (Fix type…), choose « Capteur binaire (binary_sensor) » (Binary sensor (binary_sensor)) for this command (the preview says whether it will be published; if not, also set publication to « Toujours » (Always)), or add the commands in Jeedom. |
| plusieurs ordres On/Off — reliez à l’état, dans Jeedom, ceux qui pilotent l’appareil (several On/Off orders — link to the status, in Jeedom, those that control the device) | The device carries several On and Off commands (for example a water heater where one pair drives the relay and another changes a mode). The plugin keeps the pair linked to the status; here none is safely linked, and it does not guess: no switch in Home Assistant, the other entities of the device stay published. In Jeedom, link the On command and the Off command that control the device to its status: for a virtual device, « Commande information à mettre à jour » (Status command to update) of each action; for another plugin, the linked status command of the action. Do not change the value the action writes (for a virtual device, its « Valeur » (Value) field is that value), nor the generic types, then « Relire Jeedom » (Re-read Jeedom). Forcing publication does not lift this block. |

**2. Blocks as the device is configured**

| Cause shown | Meaning |
|---|---|
| types génériques non configurés dans Jeedom (generic types not configured in Jeedom) | No command has a generic type (button « Ouvrir les types génériques » (Open generic types)). |
| aucune commande Info/Action exploitable (no usable Info/Action command) | The device has no usable command. |

**3. Publication impossible: a capability is missing**

| Cause shown | Meaning |
|---|---|
| commande non pilotable (pas d’ordre On/Off) (command not controllable (no On/Off order)) | Home Assistant could not send a command. |
| pas de retour d’état exploitable (no usable state feedback) | Home Assistant could not read the state. |

**4. « En cas de doute » (In case of doubt) setting**

| Cause shown | What to do |
|---|---|
| reconnu avec un léger doute, non publié avec le réglage « En cas de doute » sur « Ne pas publier » (recognised with a slight doubt, not published with the « En cas de doute » (In case of doubt) setting on « Ne pas publier » (Do not publish)) | « Publier quand même » (Publish anyway) on the sheet (this device only), or « En cas de doute » (In case of doubt) on « Publier » (Publish) in the « Choisir ce qui est publié » (Choose what is published) panel (all devices in this case). Changing the type does not lift this block. |
| la reconnaissance est trop incertaine pour le réglage choisi (recognition is too uncertain for the chosen setting) | Same. |

**5. Type not publishable**

These causes are shown with a warning triangle, count as **blocked**, and are the target of the « Voir la première commande bloquée » (See the first blocked command) link.

| Cause shown | What to do |
|---|---|
| aucun type Home Assistant identifié pour cette commande (no Home Assistant type identified for this command) | With « Corriger le type… » (Fix type…), choose another type, or go back to « Automatique » (Automatic). |
| aucun type Home Assistant candidat à valider (no candidate Home Assistant type to validate) | Same. |

**6. Ignored commands** (never counted as faults)

These commands have no equivalent in Home Assistant; there is nothing to do. They are folded under the table, not in boxes.

| Cause | Meaning |
|---|---|
| sans équivalent dans Home Assistant (no equivalent in Home Assistant) | No Home Assistant type supports this command. |
| type pas encore pris en charge par le plugin (type not yet supported by the plugin) | None of the Jeedom types of the command is recognised by the plugin (the list of supported types is given above). |
| non pris en charge par le plugin (not supported by the plugin) | The requested Home Assistant type is not opened by the plugin: the folded line says so. |

**7. Deliberate exclusions** (never counted as problems)

| Cause (tooltip of the « Exclue » (Excluded) line) | Origin |
|---|---|
| exclu manuellement (équipement) (manually excluded (device)) | « Jamais » (Never) setting of the device. |
| exclu manuellement (commande) (manually excluded (command)) | « Jamais » (Never) setting of an entity. |
| exclu de Jeedom2HA (équipement dans la liste d’exclusions) (excluded from Jeedom2HA (device in the exclusion list)) | Exclusion setting specific to the device, set in Jeedom outside the plugin (by a script, for example). No button in the plugin sets it. |
| exclu de Jeedom2HA (plugin source dans la liste d’exclusions) (excluded from Jeedom2HA (source plugin in the exclusion list)) | Plugin unticked in the « Choisir ce qui est publié » (Choose what is published) panel (Par plugin (By plugin)). |
| exclu de Jeedom2HA (pièce dans la liste d’exclusions) (excluded from Jeedom2HA (room in the exclusion list)) | Exclusion of the room, set from its card or its detail (see [Exclude a room](#exclure-une-pièce-exclude-a-room)). Except devices exposed to HomeKit (active): they are not dropped by their room. |

In the room, the **cause** of an « Exclu » (Excluded) device is stated in plain words, without opening the configuration: in the tooltip of its line in the tree (« par le plugin X » (by plugin X), « par la pièce » (by the room), « individuelle » (individual)), in its sheet (the full sentence and where to act) and, for the whole room, in the « Exclus : » (Excluded:) line of the room (for example « 2 par le plugin X, 1 individuelle » (2 by plugin X, 1 individual)) and in the tooltip of the « N exclus » (N excluded) mark on its tile. This is not an extra state. The plugin name is the one shown by Jeedom; if it cannot be found, it reads « par son plugin » (by its plugin). « par la pièce » (by the room) matches the exclusion of the room, « par le plugin » (by the plugin) the exclusion of the plugin (« Choisir ce qui est publié » (Choose what is published) panel), « individuelle » (individual) the « Jamais » (Never) setting or the device-specific setting in Jeedom. Only one cause is stated per device, in Jeedom's order of priority; when it cannot be determined (commands excluded for different reasons), the « Exclus : » (Excluded:) line counts the device under « autre » (other).

To re-include a manually excluded device, choose « Automatique » (Automatic). For a plugin exclusion, tick the plugin again in the « Choisir ce qui est publié » (Choose what is published) panel then apply; for a room exclusion, use « Ne plus exclure la pièce… » (Stop excluding the room…). For the device-specific setting, remove it on the device in Jeedom, then run « Relire Jeedom » (Re-read Jeedom).

**8. Neutral state**

| Cause | Meaning |
|---|---|
| équipement désactivé dans Jeedom (device disabled in Jeedom) | Re-enable the device in Jeedom if you wish. The « Désactivé » (Disabled) state is in italics. |

**9. Incident to check in the logs**

| Cause shown | Meaning |
|---|---|
| échec de la publication MQTT à la dernière relecture (MQTT publication failed at the last re-reading) | Publishing to the broker failed during the last re-reading. Trigger a republish; if the message persists, check the logs. |

If a box shows a technical text or a list of codes instead of one of these sentences, download the support diagnostic ([Check the installation](#-vérifier-linstallation--check-the-installation)) and attach it to your help request. A cause unknown to the plugin (newer daemon) classes the command as « Bloquée » (Blocked): the raw code is shown in the tooltip.

### Tips

A **tip** (« Conseil ») accompanies a device that is **published** (or to be applied) and could do better. It is not a state: the badge stays « Publié » (Published), and the mention « Conseil » (Tip) is added next to it. The tip's sheet follows the same template as the causes, with an information icon.

| What the sheet says | What you can do |
|---|---|
| « 3 sorties pourraient être pilotables. » (3 outputs could be controllable.) (or « Cet équipement pourrait être pilotable. » (This device could be controllable.)) — the On and Off commands exist, but Jeedom does not say which state each one matches: they are published as read-only. | « Ouvrir l'équipement dans Jeedom » (Open the device in Jeedom): in each On / Off command, fill in the « Valeur » (Value) field with the state of the same output, then click « Relire Jeedom » (Re-read Jeedom). |
| « Publié comme capteur d'ouverture. » (Published as an opening sensor.) — without typed Open and Close commands, Home Assistant can only read its state (gate, garage door). | « Ouvrir les types génériques » (Open generic types): give the opening and closing commands their gate or garage type, then « Relire Jeedom » (Re-read Jeedom). |
| « La vitesse n'est pas reprise. » (The speed is not carried over.) — the plugin publishes this fan as a switch (on / off); speed fans are not yet supported. | Nothing: this is a limitation of the plugin. |
| « Le nom dit « … », les types Jeedom disent « … ». » (The name says "…", the Jeedom types say "…".) | « Corriger le type… » (Fix type…), or correct the generic types in Jeedom. |

On the plugin page, devices that have a tip appear after the blocked ones in the « À faire » (To do) block, and the « conseils » (tips) chip filters them; in the room, they are listed under « Conseils dans cette pièce » (Tips in this room). These two places only appear if the number of tips is known without reading each sheet: otherwise, the tip is found in the device's sheet.

---

## Troubleshooting

| Symptom | Where to look | Action |
|---|---|---|
| I don't know where to start | « ⋯ » menu of the status bar | Run « Vérifier l'installation… » (Check the installation…): it stops at the first « À corriger » (To fix) item and offers the remedy. |
| The daemon does not start | Status bar, « Démon » (Daemon) indicator: « Arrêté » (Stopped) | Re-run the installation of the dependencies, then start the daemon. Check the `jeedom2ha` log. |
| The broker is not reachable | « MQTT » indicator: « Déconnecté » (Disconnected) | In the plugin configuration, check the settings with « Tester seulement » (Test only), then « Tester, enregistrer et redémarrer le démon » (Test, save and restart the daemon). |
| Home Assistant shows nothing | « Home Assistant » indicator (« Non confirmé » (Not confirmed) is not an error); in Home Assistant, Settings › Devices & services › MQTT | Check Home Assistant's MQTT integration, its broker and its discovery (see [Check the installation](#-vérifier-linstallation--check-the-installation)). |
| Action buttons are greyed out | Explanation line under the status bar | Fix the daemon or MQTT: see [the status bar](#la-barre-détat-status-bar). |
| A device is missing from Home Assistant | « bloqués » (blocked) chip or search, then the device's sheet | Follow the cause sheet: see [Causes of blocking](#causes-of-blocking). |
| A device is read-only although it should be controllable | « Conseil » (Tip) mention on its sheet | Follow the tip: see [Tips](#tips). |
| A setting has no effect in Home Assistant | « À appliquer » (To apply) badge, « Appliquer » (Apply) button on the sheet or in the status bar | Click « Appliquer » (Apply), or run « Relire Jeedom » (Re-read Jeedom). |
| Home Assistant has lost its devices | Settings › Devices & services › MQTT, in Home Assistant | « Republier tout » (Republish all). |
| States do not update | Status bar | Check the daemon and MQTT, then the `jeedom2ha` log. |
| The status bar seems frozen | It is re-read every 30 seconds only when the tab is visible, and after each action | Return to the tab, or reload the page. |

Logs: **Jeedom → Analyse (Analysis) → Logs → `jeedom2ha`** (the plugin), `jeedom2ha_daemon` (commands received from Home Assistant and refusals), `jeedom2ha_packages` (the installation). To report a problem: [github.com/alexsahut/jeedom2ha/issues](https://github.com/alexsahut/jeedom2ha/issues).

---

## Appendices

### Appendix: rooms in Home Assistant (suggested area)

> **The Home Assistant area is fixed when the device is created.** Moving a device from one room to another in Jeedom afterwards does not move it in Home Assistant.

The plugin passes to Home Assistant the **Jeedom room** of each device, as a « zone suggérée » (suggested area) (`suggested_area`). If you rename the room in Jeedom, the plugin updates this information at the next re-reading of Jeedom.

Home Assistant uses this suggested area **only at creation** of the device. If you move a device from one room to another in Jeedom afterwards, the device stays in its former area in Home Assistant.

To move it:

- **Option 1 — Remove from Home Assistant, then re-read Jeedom.** Use « Supprimer de Home Assistant… » (Remove from Home Assistant…) on the device, the room or the whole house, then « Relire Jeedom » (Re-read Jeedom): the re-reading reads the current room and recreates the entities. (« Republier » (Republish) alone is not enough: it works on what the last full reading read and does not re-read Jeedom; if you have just moved the device, re-read Jeedom first.) Customisations made in Home Assistant (icons, aliases, history, automations) may be lost: read the warning in the confirmation.
- **Option 2 — Manual move.** In Home Assistant: **Settings › Devices & services › MQTT**, open the device (it carries the name of the Jeedom device) and change its area.

### Appendix: names and identifiers in Home Assistant

**The device name is the name of the Jeedom device**, accents included, identical for all the entities of this device. The name of an entity follows a simple rule:

- **a device with a single entity**: the entity carries the name of the device (Home Assistant displays it as the device);
- **a device with several entities** (for example a socket with power and energy measurements): the **main entity** (light, switch, shutter…) carries the **name of the device**, and Home Assistant displays it under the device name; the **other entities** carry the name of their **command**, which Home Assistant displays after the device name.

A scenario button carries the name of the scenario.

**The device « Jeedom (jeedom2ha) »** (Jeedom (jeedom2ha)) is the bridge itself, not a Jeedom device: all your devices are « Connectés via Jeedom (jeedom2ha) » (Connected via Jeedom (jeedom2ha)), and its « État du pont » (Bridge status) entity shows « Connecté » (Connected) when the daemon is online, « Déconnecté » (Disconnected) when it is stopped.

**Renaming in Jeedom.** The new name reaches Home Assistant at the **next re-reading of Jeedom**, or when the daemon restarts (it re-reads Jeedom); « Republier » (Republish) is not enough, because it does not re-read Jeedom. The plugin does not act when the device is saved in Jeedom. Remember to run « Relire Jeedom » (Re-read Jeedom) after a rename.

**What the plugin does not touch.** A device or entity name, or a room, that you chose yourself in Home Assistant stands: the plugin does not overwrite it. The `entity_id` and names of entities already created do not change either: the update only changes the default displayed names. For the room, see the previous appendix: Home Assistant applies it only when the device is created.

**`entity_id` of created or recreated entities.** The `entity_id` is the technical identifier cited by automations, scripts and dashboard cards. For any **new or recreated** entity, the plugin asks Home Assistant for a technical and stable `entity_id`, of the form `<domaine>.jeedom2ha_<numéro de l'équipement>` (followed by the command number for entities specific to a command), for example `sensor.jeedom2ha_579_5795`. Home Assistant uses it only **at the creation** of the entity, and it then replaces an `entity_id` that you may have customised before deleting the entity.

Consequences:

- an entity **deleted then recreated takes back its technical `entity_id`**: the automations, scripts and cards that cite it keep working, even if you renamed the device;
- an entity whose current `entity_id` comes from a readable name **changes once** to the technical form if you recreate it;
- dashboard cards cite the `entity_id`, not the displayed name: only voice (Assist) relies on the name.

### Appendix: naming devices

For **lights**, **shutters** and **sockets/switches**, the plugin also reads the **device name**. If the name contains one of the words below, the device is ruled out for that type, with the cause « un mot du nom de l’équipement écarte ce type » (a word in the device name rules out this type).

The word must appear **as a whole word** in the name (case does not matter): « Lampe tableau » (Lamp board) is not ruled out because of the « eau » (water) inside « tableau » (board), but « Lampe prise 2 » (Lamp socket 2) is, because of « prise » (socket).

| For the type | Words that rule it out |
|---|---|
| **Light** (`light`) | chauffage, radiateur, thermostat, heater, chaudiere, chaudière, poele, poêle; chauffe-eau, eau, water, cumulus, ballon; piscine, pool, filtration, filtre, pompe; prise, plug, socket; fumée, smoke, incendie, feu, fire, alarme, sirene, sirène; volet, store, cover, blind, shutter, garage, portail |
| **Socket / switch** (`switch`) | lumière, lumiere, light, lampe, ampoule; volet, store, cover, blind, shutter, portail, garage; chauffage, radiateur, thermostat, heater; fumée, smoke, alarme, sirene |
| **Shutter** (`cover`) | lumière, lumiere, light, lampe, ampoule; chauffage, radiateur, thermostat, heater; prise, plug, socket; fumée, smoke, alarme, sirene |

Examples: « Lumière garage » (Garage light), « Lampe salle d'eau » (Lamp bathroom (salle d'eau)) (« eau » (water) is a whole word after the apostrophe) or « Éclairage piscine » (Pool lighting) are not published as lights. This is not a « doute » (doubt) in the sense of the « En cas de doute » (In case of doubt) setting: the device stays blocked whatever that setting.

What to do: the device sheet offers « Publier quand même » (Publish anyway) (its publication moves to « Toujours » (Always), then « Appliquer » (Apply) sends it) or « Renommer l’équipement dans Jeedom, puis Relire Jeedom » (Rename the device in Jeedom, then Re-read Jeedom). Correcting the type is not enough in this case: the name keeps ruling out the type, and the device stays blocked as long as its publication is not set to « Toujours » (Always).

### Appendix: duration of actions

The « Republier » (Republish) and « Supprimer de Home Assistant » (Remove from Home Assistant) actions may take time on a large house. The daemon never stops midway: it is the screen that stops waiting.

- If the action exceeds about 60 seconds, the following message is shown: « L'action Home Assistant dure plus longtemps que prévu (plus de 60 s). Elle peut se poursuivre côté démon : actualisez la page dans un instant pour voir le résultat. » (The Home Assistant action is taking longer than expected (more than 60 s). It may continue on the daemon side: refresh the page in a moment to see the result.) Wait a few seconds, reload the page: the banner and the room then reflect the actual result.
- If the daemon answers with an immediate error: « Le démon a renvoyé une erreur pendant l'action Home Assistant — consultez les logs du plugin » (The daemon returned an error during the Home Assistant action — check the plugin logs). Then check the `jeedom2ha` log.
- If the daemon does not answer at all: « Le démon ne répond pas (timeout API) — vérifiez qu'il est bien démarré » (The daemon does not respond (API timeout) — check that it is started).
- If another action is already running: « Une action Home Assistant est déjà en cours. » (A Home Assistant action is already running.) Wait for it to finish, reload the page, then try again.

### Appendix: version history

See the [changelog](changelog.md) and, for the beta's new features, the [beta changelog](changelog_beta.md).
