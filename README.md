# Jeedom2HA

[English version](README.en.md)

**Retrouvez vos équipements Jeedom dans Home Assistant, sans les reconfigurer à la main.**

Jeedom2HA est un plugin Jeedom qui publie vos équipements dans Home Assistant par l'intermédiaire d'un broker MQTT, grâce à la découverte automatique (*MQTT Discovery*). Jeedom reste le moteur qui exécute vos scénarios et vos commandes ; Home Assistant devient une interface supplémentaire pour voir et piloter votre maison.

## À quoi sert-il ?

- Vos équipements Jeedom apparaissent dans Home Assistant comme des appareils natifs, rangés dans les mêmes pièces.
- Les états remontent en continu de Jeedom vers Home Assistant.
- Les lumières (état, luminosité) et les volets (ouvert/fermé, position) remontent leur état réel dès que l'équipement Jeedom a une commande d'information ; sans elle, Home Assistant affiche un état supposé. Limites notables : un volet à état binaire avec curseur ne remonte pas sa position, et la position n'est jamais inversée. Détail dans la section « Limites » de la [documentation](docs/fr_FR/index.md#limites--état-réel-des-lumières-et-des-volets).
- Les portails et portes de garage à état numérique deviennent des ouvrants (ouvrir, fermer, état réel) ; avant d'envoyer une bascule, le plugin relit l'état dans Jeedom et refuse l'ordre si le portail est déjà dans la position demandée ou en route vers elle ; si l'état est « arrêté » ou inconnu, l'ordre est transmis et la logique Jeedom décide du mouvement. Détail dans la section « Portails et portes de garage » de la [documentation](docs/fr_FR/index.md#portails-et-portes-de-garage).
- Les vannes d'arrosage et robinets (types Homebridge état / ouvrir / fermer) deviennent des vannes (ouvrir, fermer, état réel), une par zone. Détail dans la section « Vannes d'arrosage » de la [documentation](docs/fr_FR/index.md#vannes-darrosage).
- Les serrures (état, verrouiller, déverrouiller) deviennent des serrures (état réel, jamais supposé) ; l'exposition à Assist reste votre choix dans Home Assistant. Détail dans la section « Serrures » de la [documentation](docs/fr_FR/index.md#serrures).
- Les thermostats montrent la température, la consigne, le mode (chauffe ou arrêt), le preset et la chauffe en cours, et se pilotent (consigne, arrêt, presets) ; le verrouillage est un interrupteur séparé. Détail dans la section « Thermostats » de la [documentation](docs/fr_FR/index.md#thermostats).
- Vous pilotez ces équipements depuis Home Assistant, et c'est Jeedom qui exécute l'ordre.
- Pour chaque équipement, le plugin indique s'il sera publié dans Home Assistant et, sinon, pourquoi, avec la piste pour y remédier.
- Vous gardez la main : vous pouvez exclure un équipement ou une pièce, ou forcer le type d'un équipement.

## Prérequis

- Jeedom en version **4.5 ou supérieure**.
- Un système **Debian 12**.
- Un **broker MQTT** accessible depuis Jeedom : le plugin MQTT Manager (recommandé) ou un broker externe (Mosquitto, par exemple).
- **Home Assistant** avec l'intégration **MQTT** en service et la découverte automatique (*discovery*) activée.

## Installation en bref

jeedom2ha est un plugin gratuit, sous licence AGPL, distribué sur GitHub.

1. Dans Jeedom, ajoutez le plugin depuis la source Github, branche `stable`, en suivant [Installer depuis GitHub](docs/fr_FR/installation-github.md).
2. Activez le plugin : l'installation des dépendances se lance d'elle-même. Attendez qu'elle soit terminée.
3. Saisissez et sauvegardez la connexion au broker MQTT, puis démarrez (ou redémarrez) le démon.
4. Dans Home Assistant, ouvrez **Paramètres → Appareils et services → MQTT** : vos équipements apparaissent.

## Installer depuis GitHub

Jeedom installe le plugin depuis la branche `stable` de ce dépôt et propose ensuite ses mises à jour. La branche `beta` est réservée aux essais. Une archive ZIP reste possible en secours, sans mise à jour proposée par Jeedom. La procédure complète est ici : [docs/fr_FR/installation-github.md](docs/fr_FR/installation-github.md).

## Documentation détaillée

Le guide complet (configuration, lecture de l'écran, causes de non-publication, dépannage) est ici : [docs/fr_FR/index.md](docs/fr_FR/index.md). L'historique des versions est dans le [changelog](docs/fr_FR/changelog.md), et les nouveautés de la bêta, plus récentes, dans le [changelog beta](docs/fr_FR/changelog_beta.md).

## Un problème, une question ?

Ouvrez un ticket sur la page [Issues](https://github.com/alexsahut/jeedom2ha/issues) du projet, en joignant si possible un extrait du journal `jeedom2ha` (Jeedom → Analyse → Logs).

## Licence

Ce plugin est publié sous [AGPL-3.0-or-later](LICENSE). Auteur : Alexandre SAHUT.

Le champ `licence` de `plugin_info/info.json` vaut `AGPL` : il désigne cette licence AGPL-3.0-or-later.
