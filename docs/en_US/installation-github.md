# Installing from GitHub (beta)

This page describes how to install jeedom2ha **from a GitHub archive**, without going through the Jeedom Market. It is intended for beta testers who want to try the plugin before (or outside) a publication on the Market.

The plugin is not yet available on the Market: this page is the only way to install it. The prerequisites are in [Requirements and installation](index.md#requirements-and-installation).

---

## Which branch should I download?

As of the date this page was written (October 2026), the **`main`** branch is the reference for this installation. The `beta` branch will only become the reference branch **once it has been released**; until that is announced, use `main`. This page will then be updated.

---

## Prerequisites

- Jeedom version 4.5 or higher, on Debian 12.
- An **MQTT broker**: a local Mosquitto or a broker already in service. The connection settings are described in the section [Connecting to the MQTT broker](index.md#connection-to-the-mqtt-broker) of the guide.
- **Home Assistant** with the MQTT integration running and automatic discovery (*discovery*) enabled.
- Command-line access to the Jeedom machine, with administrator rights (`sudo`).

---

## Installation

### 1. Get the archive

Download the archive of the `main` branch from this address:

`https://github.com/alexsahut/jeedom2ha/archive/refs/heads/main.zip`

### 2. Extract and place the plugin

The GitHub archive contains a folder named **`jeedom2ha-main`**. It must be renamed to **`jeedom2ha`** and placed under `/var/www/html/plugins/`.

```bash
unzip main.zip
sudo mv jeedom2ha-main /var/www/html/plugins/jeedom2ha
sudo chown -R www-data:www-data /var/www/html/plugins/jeedom2ha
```

The folder name matters: Jeedom only recognises the plugin if it is located in `plugins/jeedom2ha`.

The archive also contains development folders (`tests/`, `scripts/`, `_bmad-output/`, `docs/`) which have no effect on Jeedom: you can leave them in place. A package stripped of these folders will be provided by the releases.

### 3. Enable the plugin

In Jeedom: **Plugins → Gestion des plugins → jeedom2ha → Activer** (Plugins → Plugin management → jeedom2ha → Enable).

### 4. Install the dependencies

Enabling the plugin starts the installation of the dependencies by itself: allow a few minutes. Follow it in the log `jeedom2ha_packages`, until the line « End of package installation ». Only click **« Relancer »** (Restart) in the « Dépendances » (Dependencies) area if their state stays « NOK » once the installation is finished: a second launch during the installation is refused (« une installation est déjà en cours » (an installation is already in progress)).

During this installation, Jeedom may try to start the daemon (the background process that runs the plugin) too early: the log `jeedom2ha` then shows « Failed to start daemon within 20s », and the log `jeedom2ha_daemon` shows « No module named 'jeedomdaemon' ». This has no consequence: the daemon starts normally as soon as the dependencies are installed.

### 5. Configure the MQTT broker

Enter the host and port of the broker, then click « Tester, enregistrer et redémarrer le démon » (Test, save and restart the daemon). All the fields are described in [Configuration](index.md#configuration); the complete step-by-step guide is in [Getting started](premiers-pas.md).

### 6. Check the daemon

- On the plugin page, the daemon must be **« OK »**.
- The status of the bridge `jeedom2ha/bridge/status` must be published on the broker. The status bar of the plugin page must then display « Démon » (Daemon): « Actif » (Active) and « MQTT » : « Connecté » (Connected).

---

## Success check

The installation is successful when the plugin page in Jeedom **lists the discovered devices** and offers the button **« Relire Jeedom »** (Re-read Jeedom). Then, in Home Assistant, open **Paramètres › Appareils et services › MQTT** (Settings › Devices & services › MQTT) to find your devices (see [First publication – the starter guide](index.md#-le-guide-de-démarrage--the-start-guide)).

---

## Upgrade and rollback

> This procedure is described here; it has not been tested on a real installation as of the date this page was written.

**Before any upgrade, keep a copy of the old folder outside `/var/www/html/plugins/`** (for example in your home folder), so that Jeedom does not take it for a plugin:

```bash
sudo cp -a /var/www/html/plugins/jeedom2ha ~/jeedom2ha.sauvegarde
```

**Upgrade**: download the archive again, extract it, then copy its contents **over** the existing folder. Do not use `mv` to a folder that already exists: the new folder would end up nested inside the old one and Jeedom would keep running the old version.

```bash
unzip main.zip
sudo cp -a jeedom2ha-main/. /var/www/html/plugins/jeedom2ha/
sudo chown -R www-data:www-data /var/www/html/plugins/jeedom2ha
```

Then re-run the dependencies if Jeedom asks for it, then restart the daemon. Files from the old version that no longer exist in the new one are not deleted by this copy; if in doubt, start again from a clean installation (rollback below, then initial installation).

**Rollback**: restore the archive or the folder kept previously in place of the `plugins/jeedom2ha` folder, reset the permissions (`chown -R www-data:www-data`), then restart the daemon.

---

## What is not needed

- **Docker**: it is only used as a demonstration tool for development. It is not required for a real installation.
- **The Virtuel plugin** (the Jeedom virtual-device plugin): it is only used by the demonstration environment. A real installation does not need it.

---

## A problem?

See the section [Troubleshooting](index.md#troubleshooting) of the guide, or open a ticket on the project's [Issues](https://github.com/alexsahut/jeedom2ha/issues) page, attaching if possible an extract of the `jeedom2ha` log.
