<!--
COMPTEURS:DEBUT — BLOC ISOLÉ, À RÉÉCRIRE SEUL SI LA SÉMANTIQUE DES ÉTATS OU DES COMPTEURS CHANGE

Maintenance header (invisible to the user):
- Rewritten by story 25.1: a device now has only ONE state (six states: Publié, À appliquer, Bloqué, Exclu,
  Désactivé, Rien à publier), read by the badge, the expanded device line and the room counters.
  The three figures of story 22.2 (published / pending / not supported) are replaced.
- State rules R1 to R8: resolveEquipmentState (desktop/js/jeedom2ha_mapping_override.js), tests in
  tests/unit/test_story_25_1_etat_unique.node.test.js. Command categories: classifyCommandCategory,
  partition of the cause codes COMMAND_CAUSE_CATEGORIES (same file).
- UI labels described here: those produced by buildRoomCounterLabels and buildEquipmentCounterLabels
  (same file), fed by summarizeRoom and summarizeEquipmentCounters, displayed by renderRoomCounters and
  renderEquipmentCounters (desktop/js/jeedom2ha_mapping_surface.js).
- Daemon fields read: sync_status.published_in_ha, sync_status.current_should_publish,
  sync_status.synced_should_publish, sync_status.override_pending, entities[].override_pending,
  commands[].published_in_ha, equipment_decision (GET /system/mapping_overrides/{eq_id}).
- Story 25.3: the plugin page reads the states of all devices in ONE call (ajax action getEquipmentStates,
  route GET /system/equipment_states) and derives from them the house gauge and the card markers with the SAME
  functions (resolveEquipmentState, summarizeRoom, then summarizeHouse, desktop/js/jeedom2ha_mapping_override.js;
  desktop/js/jeedom2ha_overview.js). A Jeedom device missing from the response is "non lu" (outside the six states).
  Tests: test_story_25_3_etats_lecture, test_story_25_3_page_b.
- Matching Node tests: test_story_25_1_etat_unique, test_story_25_1_compteurs, test_story_25_1_surface,
  test_story_20_3_compteurs_piece, test_story_22_2_compteurs_portees.
- Scope rule: no counter label (the room state line, the command line of a device, "non lu",
  loading/unavailability messages) may appear anywhere else than in this file. index.md links here with a
  simple link. The state words (badge) remain described in index.md.
- Front v2 (Lot 8): "exclus et autres" becomes "exclus ou inactifs" (glossary 3.2); "page principale" becomes "page du
  plugin"; the "conseils" chip (Lot 7) is said to be outside the six states.
- When the semantics change again, replace this whole file; nothing else in the documentation needs changing.
-->

# States and counters

Back to the [documentation](index.md#la-pièce-et-la-fiche-room-and-card).

Each Jeedom device carries **one single state**. The same word, with the same colour, appears in the room tree, in the badge to the right of the displayed device name, in the line of this detail, and in the counters under the room title. There are no figures left to match up: if the badge says « Publié » (Published), the device is counted as "published" in the room.
<!-- CAPTURE: compteurs du détail de pièce -->
![Room detail counters](../fr_FR/images/compteurs-detail-piece.png)

## How to read a state

| State (colour) | What it means | What to do |
|---|---|---|
| **Publié** (Published, green) | The device is **present in Home Assistant**, according to the real state reported by the daemon (the background process that sends Jeedom data to Home Assistant). | Nothing. If some commands are blocked, an orange note says so (« 2 bloquées » (2 blocked)). |
| **À appliquer** (To apply, blue) | The current plan and what is in Home Assistant **do not match yet**: a setting has been changed but not applied, or the device should be published and is not published yet. | Click « Appliquer » (Apply), or run « Relire Jeedom » (Re-read Jeedom). |
| **Bloqué** (Blocked, orange) | Nothing is in Home Assistant, and at least one command is **blocked** by a cause that you can fix. | Read the device's cause sheet: it says why and suggests the action that fixes it. |
| **Exclu** (Excluded, grey) | The device is deliberately left out: setting « Jamais » (Never), plugin configuration (plugins, rooms), or a setting specific to the device in Jeedom. | Nothing, it is a choice. |
| **Désactivé** (Disabled, grey, italic) | The device is disabled in Jeedom. | Re-enable it in Jeedom if you want it. |
| **Rien à publier** (Nothing to publish, grey) | No command is publishable or blocked: the commands are all ignored, or the device has no command. | Nothing. |

The word is always written, with an icon: the colour never replaces the text.

### Priorities between states

The rules are applied in this order; the first one that matches wins (« P » = the device is present in Home Assistant):

| Order | Condition | State |
|---|---|---|
| R1 | A setting is pending (except for a device never synchronised: the daemon then marks everything as pending because no applied decision exists) | À appliquer (To apply) |
| R2 | P | Publié (Published) |
| R3 | The device is disabled in Jeedom | Désactivé (Disabled) |
| R4 | The device is excluded (device decision, or all its commands excluded) | Exclu (Excluded) |
| R5 | Not P, at least one publishable command, and the current plan requests publication | À appliquer (To apply) |
| R6 | Presence unknown (older daemon), at least one publishable command, the plan does not refuse publication | À appliquer (To apply) (never « Publié » (Published)) |
| R7 | At least one blocked command | Bloqué (Blocked) |
| R8 | Otherwise | Rien à publier (Nothing to publish) |

Points to remember:

- **« Désactivé » (Disabled) takes precedence over « Exclu » (Excluded)**: a device that is both disabled and excluded is shown as « Désactivé » (Disabled), and it is counted as "disabled", never as "excluded".
- **The exclusion cause is not one more state.** « Par le plugin X » (By plugin X), « par la pièce » (by the room) and « individuelle » (individual) are notes next to the word « Exclu » (Excluded); the six states and their counts do not change. The breakdown of excluded devices in a room (the « Exclus : » (Excluded:) line of the room detail, the « N exclus » (N excluded) marker on the card) only counts devices whose cause is known: its total may be lower than the "excluded" count, the difference being labelled « autre » (other). A « Désactivé » (Disabled) device never has an exclusion cause.
- **An excluded room is not one more state.** « Pièce exclue » (Excluded room) only replaces the « n / t publiés » (n / t published) of the card and of the room line; the devices of the room switch to the « Exclu » (Excluded) state (cause « par la pièce » (by the room)) at the re-read that follows the exclusion, and the marker « N pas encore retirés » (N not yet removed) counts those that are not yet removed. A « Désactivé » (Disabled) device stays « Désactivé » (Disabled) in an excluded room.
- **There is no "partial" state**: a device for which some of its commands are in Home Assistant is « Publié » (Published), with the orange note giving the number of blocked commands.
- A device outside the publication scope (the plan does not request its publication) is never « À appliquer » (To apply): « Appliquer » (Apply) could not publish it.

## The four command categories

| Category | Definition | Counts as a fault? |
|---|---|---|
| **Publiée** (Published, green) | The command is carried by **at least one entity present** in Home Assistant. | No |
| **Bloquée** (Blocked, orange) | Absent from Home Assistant, with a cause **that you can fix**. | **Yes** |
| **Ignorée** (Ignored, grey) | Absent from Home Assistant and **with no equivalent** in Home Assistant: nothing to do. | No |
| **Exclue** (Excluded, grey) | Left out by a setting. | No |

**Ignored** commands are never counted as a fault and are not rows of the table: they are folded under the table. A cause unknown to the plugin (newer daemon) classifies the command as « Bloquée » (Blocked): it is never hidden. See [The causes of blocking](index.md#causes-of-blocking).

## The house gauge

On the plugin page, the house block repeats the same states, **device by device**, for all rooms: « N / M publiés » (N / M published), where M is the number of Jeedom devices across all tiles (including the « Sans pièce » (No room) tile) and N the ones in the **Publié** (Published) state. The gauge (the edge line) is divided, in this order, into **publiés** (published, green), **à appliquer** (to apply, blue), **bloqués** (blocked, orange), **exclus ou inactifs** (excluded or inactive, grey: excluded, disabled and nothing to publish) and **non lus** (not read, hatched). Each segment gives its count in a tooltip. The sum of the segments is always M, and the sum of the room tiles is always the house total.

- **Non lu** (Not read) is not a seventh state: it is a Jeedom device whose figures could not be read (the daemon does not know it yet, or its reading failed). It is never counted as published, blocked, excluded or disabled, and the gauge never becomes "full of not-read" when the reading did not happen: it stays neutral with a message.
- **What is not a state**: the note « N bloquées » (N blocked) of a published device is not a blocked device; it appears in the room tree and in the device detail, never in the gauge. A house with zero blocked devices can therefore contain blocked commands in published devices. Likewise, the **« conseils »** (tips) chip (shown only if their number is known without reading each sheet) counts published devices that could do better: a tip is not a state, and these devices stay counted in their state (« publié » (published) or « à appliquer » (to apply)).
- The figures are read again when the page opens, after each action, when you return to the tab after more than one minute, and by ↻ (« Actualiser les chiffres » (Refresh the figures)), whose tooltip gives the time of the last reading by the page.

## Markers on a room card

The tile of a room shows « n/t » (n published, t = devices in the room), a 4 px edge line built like the one of the house, then, **only if they are non-zero**, markers made of an icon and a number, the word in the tooltip: **bloqués** (blocked, orange), **à appliquer** (to apply, blue), **désactivés** (disabled), **rien à publier** (nothing to publish), **non lus** (not read) and **exclus** (excluded, grey). Under a house filter, the tile only counts the filtered state. These figures are **the same** as those of the room tree (room markers) and of the room detail counters: all are computed from the same reading, without reading anything again.

## The state line (under the room title)

It shows a number and a short word for each **non-zero** state, always in this order: **publié** (published), **à appliquer** (to apply), **bloqué** (blocked), **exclu** (excluded), **désactivé** (disabled), **rien à publier** (nothing to publish). A zero state is not displayed. The word is singular for 1, plural above that (« 1 publié » (1 published), « 9 publiés » (9 published), « 2 à appliquer » (2 to apply)). The sum of the numbers is the number of devices read: each device is counted once, in its single state. Each counter is a filter of the tree (one click sets it, a second click removes it), the same as the one on the plugin page.

There is **no command counter at room level**: the unit of decision is the device.

These figures come from the reading of states on the plugin page: they require no extra reading and are present as soon as the view opens. As long as this reading has not happened or has failed, the counters are not displayed, and the message from the plugin page (« Aucune synchronisation n'a encore eu lieu » (No sync has happened yet), « Mise à jour en cours… » (Update in progress…) or « Chiffres indisponibles » (Figures unavailable)) also appears in the view; never « NaN » and never a false « non lus » (not read).

When some devices of the room are not read — the daemon does not know them yet, or their reading failed — the line ends with « 1 équipement non lu » (1 device not read) or « 2 équipements non lus » (2 devices not read): they are not counted. If the daemon is an older version that does not report presence in Home Assistant, the line says so (« … dont la présence dans Home Assistant est inconnue (démon plus ancien) » (… of which presence in Home Assistant is unknown (older daemon))), and these devices are never counted as "published".

## The « À traiter dans cette pièce » (To handle in this room) list

Under the counters, the view lists the **blocked** and **to apply** devices of the room, and only those: state, name, number of commands concerned and cause, stated only once. It is produced with the same state and cause rules as the detail of a device, from the same reading as the counters: it requires no reading of the device configuration.

## The line of a displayed device

When you choose a device, **its state** is the badge on line 1 of its sheet (the same word as everywhere), and line 2 gives the plugin, the number of commands, then the detail of **its commands**, for example:

> Virtuel (Virtual, a software-defined device) · 9 commandes (9 commands) · 3 publiées (3 published) · 1 bloquée (1 blocked) · 5 ignorées (5 ignored)

Zeros are hidden, and plurals agree (« 1 publiée » (1 published), « 3 publiées » (3 published)). The categories appear in this order: published, to apply (publishable but not yet in Home Assistant), blocked, ignored, excluded. Only **blocked** commands count as a fault: in the example, the device's fault count is 1, and the 5 ignored commands do not count in it.
<!-- CAPTURE: ligne de compteurs d'un équipement déplié -->
![Expanded blocked device: why and what to do](../fr_FR/images/compteurs-equipement-deplie.png)

<!-- COMPTEURS:FIN -->
