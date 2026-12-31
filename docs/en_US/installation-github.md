# Installing from GitHub

jeedom2ha is a free plugin, under the AGPL licence, distributed on GitHub. Jeedom can install a plugin directly from GitHub and then offer its updates: this is the recommended method, described below. A [ZIP archive](#fallback-method-the-zip-archive) remains available as a fallback.

The branch to use is **`stable`**. The `beta` branch is reserved for testing.

> The installation has been tried on a new Jeedom 4.6.2. For Jeedom 4.5, the steps were taken from its code.

---

## Prerequisites

- Jeedom version 4.5 or higher, on Debian 12, with Internet access and an administrator account.
- An **MQTT broker**: a local Mosquitto or a broker already in service. The connection settings are described in the section [Connecting to the MQTT broker](index.md#connection-to-the-mqtt-broker) of the guide.
- **Home Assistant** with the MQTT integration running and automatic discovery (*discovery*) enabled.

---

## Installation

The Jeedom labels are given in French, with an English explanation.

### 1. Enable the Github source in Jeedom

Without this step, « Github » does not appear in the add window of step 2.

1. Open **Réglages → Système → Configuration** (Settings → System → Configuration), tab **« Mises à jour/Market »** (Updates/Market).
2. Under **« Configuration des dépôts »** (Repository configuration), open the **« Github »** tab and tick **« Activer Github »** (Enable Github). Leave the other fields as they are.
3. Save the configuration.

### 2. Add the plugin

1. Open **Plugins → Gestion des plugins** (Plugins → Plugin management). In the **« Gestion »** (Management) area, click the **« Plugins »** tile (**+** icon): the **« Ajouter un plugin »** (Add a plugin) window opens.
2. In **« Type de source »** (Source type), choose **« Github »**, then fill in the fields:

| Field | Value |
| --- | --- |
| « ID logique du plugin » (Plugin logical ID) | `jeedom2ha` |
| « Utilisateur ou organisation du dépôt » (Repository user or organisation) | `alexsahut` |
| « Nom du dépôt » (Repository name) | `jeedom2ha` |
| « Token (facultatif) » (Token, optional) | leave empty |
| « Branche » (Branch) | `stable` |

3. Click **« Sauvegarder »** (Save): Jeedom downloads and installs the plugin, then only displays **« Sauvegarde réussie »** (Saved successfully). The plugin is then installed, but not yet enabled.
4. Reload the **Gestion des plugins** (Plugin management) page: jeedom2ha appears there. If it does not, the download has probably failed: open the `update` log.

> **The « Branche » (Branch) field offers `master` by default: replace it with `stable`.** This repository has no `master` branch.

**The red warning at the top of the window** is the one Jeedom displays for any plugin installed from outside the Market; it does not report an error. It has a real consequence: the Jeedom team does not help with this plugin, and it also announces the « perte globale d'assistance » (overall loss of assistance) on its part, so not only for jeedom2ha. If you rely on assistance from Jeedom, make an informed decision before continuing. For jeedom2ha, ask for help on the project's [Issues](https://github.com/alexsahut/jeedom2ha/issues) page.

### 3. Enable the plugin

In Jeedom: **Plugins → Gestion des plugins → jeedom2ha → Activer** (Plugins → Plugin management → jeedom2ha → Enable).

### 4. Install the dependencies

Enabling the plugin starts the installation of the dependencies by itself: allow a few minutes. Follow it in the log `jeedom2ha_packages`, until the line « End of package installation ». Only click **« Relancer »** (Restart) in the « Dépendances » (Dependencies) area if their state stays « NOK » once the installation is finished: a second launch during the installation is refused (« une installation est déjà en cours » (an installation is already in progress)).

During this installation, Jeedom may try to start the daemon (the background process that runs the plugin) too early: the log `jeedom2ha` then shows « Failed to start daemon within 20s », and the log `jeedom2ha_daemon` shows « No module named 'jeedomdaemon' ». This has no consequence: the daemon starts normally as soon as the dependencies are installed.

### 5. Configure the MQTT broker

Enter the host and port of the broker (if the broker runs on the Jeedom machine, the host is `127.0.0.1`), then click « Tester, enregistrer et redémarrer le démon » (Test, save and restart the daemon). All the fields are described in [Configuration](index.md#configuration); the complete step-by-step guide is in [Getting started](premiers-pas.md).

### 6. Check the daemon

- On the plugin page, the daemon must be **« OK »**.
- The status of the bridge `jeedom2ha/bridge/status` must be published on the broker. The status bar of the plugin page must then display « Démon » (Daemon): « Actif » (Active) and « MQTT » : « Connecté » (Connected).

---

## Success check

The installation is successful when the plugin page in Jeedom **lists the discovered devices** and offers the button **« Relire Jeedom »** (Re-read Jeedom). Then, in Home Assistant, open **Paramètres › Appareils et services › MQTT** (Settings › Devices & services › MQTT) to find your devices (see [First publication – the starter guide](index.md#-le-guide-de-démarrage--the-start-guide)).

On a new Jeedom, the list is empty: [create a device first](premiers-pas.md#is-your-jeedom-empty).

### Which version is installed?

For a plugin installed from GitHub, Jeedom displays a long string of letters and digits (the *commit*) as the version, not the version number. The number, for example 1.3.0, can be read in two places:

- **in Home Assistant**, once the plugin is connected: **Paramètres › Appareils et services › MQTT** (Settings › Devices & services › MQTT), device **« Jeedom (jeedom2ha) »**, firmware version;
- **in Jeedom**, on the plugin page: menu **« ⋯ » › « Vérifier l'installation… »** (Check the installation…), **« Pour le support »** (For support) part; the number is in the downloaded diagnostic file, under `versions`, line `plugin`.

---

## Update and rollback

> The update has been tried on a new Jeedom 4.6.2. The rollback has not been tested on a real installation.

**Before any update**, make a Jeedom backup (**Réglages → Système → Sauvegardes** (Settings → System → Backups)). You can also keep a copy of the plugin folder, **outside `/var/www/html/plugins/`** so that Jeedom does not take it for a plugin:

```bash
sudo cp -a /var/www/html/plugins/jeedom2ha ~/jeedom2ha.sauvegarde
```

**Update**: open **Réglages → Système → Centre de mise à jour** (Settings → System → Update centre) and click **« Vérifier les mises à jour »** (Check for updates). When the `stable` branch has changed, the jeedom2ha line offers **« Mettre à jour »** (Update). Then re-run the dependencies if Jeedom asks for it, and check that the daemon is « OK ».

> **After an update, or after re-enabling the plugin, the daemon is stopped.** Jeedom only restarts it at its check, every 5 minutes: wait up to 5 minutes, or start it yourself in the « Démon » (Daemon) area of the plugin configuration page. In the meantime, your devices are unavailable in Home Assistant.

**Rollback**: Jeedom does not offer to return to the previous version from this page. Two options:

- restore the Jeedom backup: the whole of Jeedom then goes back to the date of the backup, not only the plugin;
- put the copy of the folder back in place of `plugins/jeedom2ha`, then restart the daemon:

```bash
sudo mv /var/www/html/plugins/jeedom2ha ~/jeedom2ha.remplace
sudo cp -a ~/jeedom2ha.sauvegarde /var/www/html/plugins/jeedom2ha
sudo chown -R www-data:www-data /var/www/html/plugins/jeedom2ha
```

After a rollback by copying the folder, **« Réinstaller »** (Reinstall) in the update centre would put the recent version back.

---

## Fallback method: the ZIP archive

Use it only if the Github source cannot be used. **Jeedom then does not offer the plugin updates**: it is up to you to repeat the operation. You need command-line access to the Jeedom machine, with administrator rights (`sudo`).

Download the archive of the `stable` branch: `https://github.com/alexsahut/jeedom2ha/archive/refs/heads/stable.zip`. It contains a folder **`jeedom2ha-stable`**, to be renamed to **`jeedom2ha`**: Jeedom only recognises the plugin under this name.

```bash
unzip stable.zip
sudo mv jeedom2ha-stable /var/www/html/plugins/jeedom2ha
sudo chown -R www-data:www-data /var/www/html/plugins/jeedom2ha
```

Then continue from the step [Enable the plugin](#3-enable-the-plugin).

**To update from an archive**, back up as above, then copy the contents **over** the existing folder (an `mv` would nest the new folder inside the old one) and restart the daemon:

```bash
unzip stable.zip
sudo cp -a jeedom2ha-stable/. /var/www/html/plugins/jeedom2ha/
sudo chown -R www-data:www-data /var/www/html/plugins/jeedom2ha
```

### Moving from a ZIP archive to the Github source

> Deduced from the code of Jeedom 4.5 and 4.6, not tested on a real installation. Make a backup first.

Do not remove the plugin: follow steps [1](#1-enable-the-github-source-in-jeedom) and [2](#2-add-the-plugin) above with the same logical ID `jeedom2ha`. Jeedom then links the plugin already present to the Github source and installs the `stable` branch over it. Files that no longer exist in the new version may remain in place.

If the download fails, the window may still display « Sauvegarde réussie » (Saved successfully): check the `update` log and the jeedom2ha line in the update centre.

---

## Uninstalling

Follow this order: the plugin removes nothing from Home Assistant when you uninstall it.

1. **First, remove everything from Home Assistant.** The plugin and its daemon must be active, and MQTT connected. On the plugin page, open the **« ⋯ »** menu, choose **« Supprimer tout de Home Assistant… »** (Delete everything from Home Assistant…), then confirm. The published devices and scenarios are removed. Their history, and the dashboards and automations that use them, will be affected.
   If you ticked **« Publier la santé de Jeedom »** (Publish Jeedom health), also untick this box in the plugin configuration and save: the previous action does not remove the « Santé de Jeedom » (Jeedom health) device.
2. **Then uninstall the plugin** in Jeedom, from **Plugins → Gestion des plugins → jeedom2ha** (Plugins → Plugin management → jeedom2ha). **Do not click « Appliquer (n) »** (Apply (n)), which the plugin page offers after step 1: everything would be published again. Jeedom does not remind you of step 1 when you uninstall.
3. **Finally, delete the bridge device**, which remains in Home Assistant: open **Paramètres › Appareils et services › MQTT** (Settings › Devices & services › MQTT), then delete the device **« Jeedom (jeedom2ha) »**.

> **Without step 1**, the entities remain in Home Assistant, unavailable. **Disabling the plugin is not enough**: simply disabling it removes nothing from Home Assistant.

After a complete uninstallation, retained messages remain on the broker (`jeedom2ha/<id>/state` and `jeedom2ha/<id>/availability`), as well as the plugin logs in Jeedom, with no consequence in Home Assistant.

---

## What is not needed

- **Docker**: it is only used as a demonstration tool for development. It is not required for a real installation.
- **The Virtuel plugin** (the Jeedom virtual-device plugin): it is only used by the demonstration environment. A real installation does not need it.

---

## A problem?

See the section [Troubleshooting](index.md#troubleshooting) of the guide, or open a ticket on the project's [Issues](https://github.com/alexsahut/jeedom2ha/issues) page, attaching if possible an extract of the `jeedom2ha` log.
