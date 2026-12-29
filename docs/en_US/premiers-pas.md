# Getting started with jeedom2ha

**jeedom2ha publishes your Jeedom devices (Jeedom equipment) to Home Assistant.** Jeedom remains the source: nothing is changed in it.

This page is enough to get started. The screen has no help sentence: hover over an icon to see its tooltip, or follow « En savoir plus » (Learn more) to the [complete documentation](index.md).

---

## What you need

- Jeedom 4.5 or newer, on Debian 12, with the plugin installed (see [Installing from GitHub](installation-github.md)) and its dependencies (plugin page, « Dépendances » (Dependencies) block).
- The **MQTT broker** that Home Assistant already uses: the message server that Home Assistant also listens to (for example the one of the Jeedom MQTT Manager plugin, or Mosquitto).
- In Home Assistant, the **MQTT** integration, with discovery enabled (this is its default setting).

## Before you start: three rules to know

> **1. One single MQTT broker, shared with Home Assistant, and one single jeedom2ha installation per broker.** jeedom2ha and Home Assistant must use the same broker. If a second jeedom2ha installation (a test box, or a backup restored on another machine) connects to this same broker, each one removes the scenario buttons (Jeedom scenarios, which are Jeedom's automations) of the other. Connect a test box to another broker.
>
> **2. Some words in the name of a device exclude a type.** The plugin also reads the name of the device. If the name contains one of these words, as a whole word (uppercase or lowercase), the corresponding type is excluded and the device is **Bloqué** (Blocked):
>
> - for a **lumière** (light): chauffage, radiateur, thermostat, heater, chaudiere, chaudière, poele, poêle, chauffe-eau, eau, water, cumulus, ballon, piscine, pool, filtration, filtre, pompe, prise, plug, socket, fumée, smoke, incendie, feu, fire, alarme, sirene, sirène, volet, store, cover, blind, shutter, garage, portail;
> - for a **prise ou un interrupteur** (socket or switch): lumière, lumiere, light, lampe, ampoule, volet, store, cover, blind, shutter, portail, garage, chauffage, radiateur, thermostat, heater, fumée, smoke, alarme, sirene;
> - for a **volet** (shutter): lumière, lumiere, light, lampe, ampoule, chauffage, radiateur, thermostat, heater, prise, plug, socket, fumée, smoke, alarme, sirene.
>
> So a device named « Lumière garage » (Garage light), « Lampe salle d'eau » (Bathroom lamp) or « Éclairage piscine » (Pool lighting) is not published as a light. « Lampe tableau » (Board lamp) is published as a light, because « eau » is not a whole word in it. What to do: its sheet offers **« Publier quand même »** (Publish anyway) (the publication of the device switches to **« Toujours »** (Always), then **« Appliquer »** (Apply) sends it), or **« Renommer l'équipement dans Jeedom, puis Relire Jeedom »** (Rename the device in Jeedom, then Re-read Jeedom) (remove this word from the name, then click « Relire Jeedom » (Re-read Jeedom)). Correcting the type is not enough in this case: the name keeps excluding the type.
>
> **3. The room in Home Assistant is fixed at creation.** Home Assistant places each device in the area of its Jeedom room (the Jeedom « objet » (object), a grouping of equipment by room) **only once**, when it discovers it. Moving the device later to another Jeedom room does not move it in Home Assistant: change its area in Home Assistant (the [complete documentation](index.md#appendix-rooms-in-home-assistant-suggested-area) gives the two ways of doing it).

## The starter guide, in four steps

Open the plugin page (**Plugins › Communication › jeedom2ha**). As long as nothing is published, it displays **« Bienvenue dans jeedom2ha »** (Welcome to jeedom2ha) and four steps, one line each. A step is only « Fait » (Done) if the plugin has checked it; otherwise it says « À vérifier » (To check), with a button.

![The starter guide: four steps, one line each](../fr_FR/images/guide-demarrage.png)

1. **« Connecter le broker »** (Connect the broker) — **« Ouvrir la configuration MQTT »** (Open the MQTT configuration), enter the broker address (« Hôte MQTT » (MQTT host); `127.0.0.1` if the broker runs on the Jeedom machine), its port (1883 in general, 8883 with TLS), the user and the password, then **« Tester, enregistrer et redémarrer le démon »** (Test, save and restart the daemon, that is the background process that runs the plugin). Three check marks light up: « Connexion testée » (Connection tested), « Réglages enregistrés » (Settings saved), « Démon redémarré » (Daemon restarted). If the test fails, nothing is saved and the message says what to check. Return via **« Retour à la page du plugin »** (Back to the plugin page).
2. **« Vérifier Home Assistant »** (Check Home Assistant) — In Home Assistant, open **Paramètres › Appareils et services › MQTT** (Settings › Devices & services › MQTT): the device « Jeedom (jeedom2ha) » must appear there, with the entity (a readable or controllable item in Home Assistant) « État du pont » (Bridge status). Click **« Je l'ai vu »** (I can see it). Otherwise, **« Je ne le vois pas »** (I don't see it) shows the three usual causes: the MQTT integration is not installed, Home Assistant uses another broker, or MQTT discovery is disabled.
3. **« Choisir ce qui est publié »** (Choose what is published) — Everything the plugin recognises is published by default: **« Tout publier (recommandé) »** (Publish everything (recommended)), or **« Choisir… »** (Choose…) to remove a plugin, a room or a device from the start. Scenarios, however, are only published if you choose them: « Publier ces 3 » (Publish these 3) prepares those that you run by hand.
4. **« Publier les équipements »** (Publish the devices) — **« Publier dans Home Assistant »** (Publish to Home Assistant): the plugin reads Jeedom and publishes what it recognises, then offers **« Voir ma maison »** (See my house).

« Fermer » (Close) hides the guide; **« Ne plus afficher ce guide »** (Don't show this guide again) prevents it from coming back. Once the four steps are done, it no longer comes back by itself; it remains in the menu **« ⋯ » › « Guide de démarrage »** (Starter guide).

### Is your Jeedom empty?

The plugin publishes devices that already exist in Jeedom. On a new Jeedom, there is therefore nothing to publish:

1. In Jeedom, create a device with its commands and enable it.
2. Give a **type générique** (generic type) to each command, in **Outils › Types d'équipement** (Tools › Device types). For a lamp: « Lumière État » (Light state), « Lumière Bouton On » (Light button On) and « Lumière Bouton Off » (Light button Off). Save.
3. On the plugin page, click **« Relire Jeedom »** (Re-read Jeedom): the recognised device is published to Home Assistant.

## Where to find your devices in Home Assistant

In Home Assistant, open **Paramètres › Appareils et services › MQTT** (Settings › Devices & services › MQTT): it is the same path as in step 2. Each published Jeedom device is a device there, under **its Jeedom name**, placed in the area of its Jeedom room (« zone » (area) in Home Assistant, « objet » (object, a grouping of equipment by room) in Jeedom). All are « connectés via » (connected via) the device « Jeedom (jeedom2ha) ».

![Devices published by jeedom2ha in Home Assistant, with their room](../fr_FR/images/home-assistant-appareils.png)

In the sheet of a device, the block « Dans Home Assistant » (In Home Assistant) gives the identifier of each **entity** (a line that can be controlled or read in Home Assistant), for example `light.jeedom2ha_142`, with an icon to copy it. It does not change if you rename the device.

## Three questions, for each device

![The plugin page: status bar, chips, « À faire » (To do) and rooms](../fr_FR/images/page-principale.png)

**1. What is published?** The figure for the house (published out of the total) and its chips tell you. Each device carries a single word, with its colour and its icon: **Publié** (Published, green), **À appliquer** (To apply, blue), **Bloqué** (Blocked, orange), **Exclu** (Excluded), **Désactivé** (Disabled) or **Rien à publier** (Nothing to publish) (grey). The [glossary of states](index.md#state-glossary) defines them.

**2. Why not?** The list **« À faire »** (To do) gathers what needs you. In the sheet of a blocked device, a one-line strip states the cause in a few words (the tooltip ⓘ says why), with the button that fixes it and « En savoir plus » (Learn more). A published device that could do better carries a **Conseil** (Tip), in blue.

![The sheet of a blocked device: the cause in one line and the button that fixes it](../fr_FR/images/detail-equipement.png)

**3. How do I change it?** Each sheet offers the action that fits:

- **« Ouvrir les types génériques »** (Open the generic types): the lasting way. In Jeedom, each command carries a « type générique » (generic type), which states its role (« Lumière État » (Light state), « Lumière Bouton On » (Light button On)); correct it, then **« Relire Jeedom »** (Re-read Jeedom).
- **« Ouvrir l'équipement dans Jeedom »** (Open the device in Jeedom): to complete its commands, then « Relire Jeedom » (Re-read Jeedom).
- **« Corriger le type… »** (Correct the type…): to set here what Home Assistant sees, without touching Jeedom (see below).
- **« Ouvrir la configuration du plugin »** (Open the plugin configuration): when the cause is a plugin setting.
- **« Publier quand même »** (Publish anyway): when the plugin hesitates, or when the name contradicts the types.
- **« Renommer l'équipement dans Jeedom, puis Relire Jeedom »** (Rename the device in Jeedom, then Re-read Jeedom): when a word in the name excludes the wanted type.
- **« Republier »** (Republish): when sending to Home Assistant failed.
- **« Automatique | Toujours | Jamais »** (Automatic | Always | Never): let the plugin decide, publish even if it hesitates, or never publish. The setting waits: the device switches to « À appliquer » (To apply), and **« Appliquer »** (Apply) sends it (the « Appliquer (n) » (Apply (n)) button of the status bar sends all the settings waiting to be applied at once).

## Re-read Jeedom or Republish everything?

- **« Relire Jeedom »** (Re-read Jeedom) (status bar): *I changed something in Jeedom* (a device, a generic type, a name, a room). The plugin re-reads Jeedom, updates Home Assistant and applies the pending settings.
- **« Republier tout »** (Republish everything) (menu « ⋯ »): *Home Assistant has lost its devices*. The plugin resends what is already published, without re-reading Jeedom.

A change made in Jeedom always requires « Relire Jeedom » (Re-read Jeedom).

## Correct a type

From the sheet, **« Corriger le type… »** (Correct the type…) or the link in the column **« Type HA »** (HA type) (« Automatique » (Automatic) as long as the plugin chooses alone) opens the panel « Type dans Home Assistant de « Nom » » (Type in Home Assistant of "Nom"). « Pour : … » (For: …) lists the commands of the entity: the chosen type applies to the whole entity. Choose a type (« Lumière (light) »… (Light (light)…)): the « Avant » (Before) / « Après » (After) preview is displayed, with **« ID modifié »** (ID changed) if the identifier changes. Then **« Enregistrer et publier »** (Save and publish); a banner offers « Annuler » (Cancel) for a few seconds. If the plugin hesitates, « Le type seul ne suffit pas » (The type alone is not enough) offers « Publier quand même » (Publish anyway), and the button becomes « Enregistrer et publier quand même » (Save and publish anyway). Impossible types are folded under « Types impossibles pour cet équipement (N) » (Impossible types for this device (N)); the link « Types génériques » (Generic types) leads to the lasting way.

## Choose what is published

The button **« Choisir ce qui est publié… »** (Choose what is published…), at the end of the chips, sets the plugins, the rooms and the devices in the same place: **« Par pièce »** (By room) or **« Par plugin »** (By plugin), untick, the footer counts what will be removed, then click the button that says what it will do. In the header, **« En cas de doute »** (In case of doubt) (**« Publier | Ne pas publier »** (Publish | Don't publish)).

**« Non exclu » (Not excluded) does not mean « publié » (published)**: a device disabled in Jeedom, blocked or with nothing to publish stays out of Home Assistant. For a single device: « Jamais » (Never) in its sheet, then « Appliquer » (Apply).

**Scenarios** (Jeedom automations) have their own tab: a « Publier » (Publish) switch per scenario, then **« Appliquer »** (Apply). Scenarios already published stay published; a new scenario arrives unpublished, marked ✱.

## Something is wrong? « Vérifier l'installation… » (Check the installation…)

In the **« ⋯ »** menu of the status bar, **« Vérifier l'installation… »** (Check the installation…) runs the checks in order and stops at the first point « À corriger » (To fix), with the button that fixes it. For Home Assistant, **« Vu »** (Seen) or **« Pas vu »** (Not seen). To ask for help, **« Pour le support »** (For support) downloads a **« Diagnostic »** (Diagnostic) to attach to your message on the forum; the checkbox **« Pseudonymiser »** (Pseudonymise) replaces your names with aliases.

For more: the [complete documentation](index.md).
