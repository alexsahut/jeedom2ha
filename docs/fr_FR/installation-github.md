# Installer depuis GitHub

jeedom2ha est un plugin gratuit, sous licence AGPL, distribué sur GitHub. Jeedom sait installer un plugin directement depuis GitHub et proposer ensuite ses mises à jour : c'est la méthode recommandée, décrite ci-dessous. Une [archive ZIP](#méthode-de-secours--larchive-zip) reste disponible en secours.

La branche à utiliser est **`stable`**. La branche `beta` est réservée aux essais.

> L'installation a été essayée sur un Jeedom 4.6.2 neuf. Pour Jeedom 4.5, les étapes ont été relevées dans son code.

---

## Prérequis

- Jeedom en version 4.5 ou supérieure, sur Debian 12, avec un accès à Internet et un compte administrateur.
- Un **broker MQTT** : un Mosquitto local ou un broker déjà en service. Les réglages de connexion sont décrits dans la section [Connexion au broker MQTT](index.md#connexion-au-broker-mqtt) du guide.
- **Home Assistant** avec l'intégration MQTT en service et la découverte automatique (*discovery*) activée.

---

## Installation

### 1. Activer la source Github dans Jeedom

Sans cette étape, « Github » n'apparaît pas dans la fenêtre d'ajout de l'étape 2.

1. Ouvrez **Réglages → Système → Configuration**, onglet **« Mises à jour/Market »**.
2. Dans **« Configuration des dépôts »**, ouvrez l'onglet **« Github »** et cochez **« Activer Github »**. Laissez les autres champs tels quels.
3. Sauvegardez la configuration.

### 2. Ajouter le plugin

1. Ouvrez **Plugins → Gestion des plugins**. Dans la zone **« Gestion »**, cliquez sur la tuile **« Plugins »** (icône **+**) : la fenêtre **« Ajouter un plugin »** s'ouvre.
2. Dans **« Type de source »**, choisissez **« Github »**, puis remplissez les champs :

| Champ | Valeur |
| --- | --- |
| « ID logique du plugin » | `jeedom2ha` |
| « Utilisateur ou organisation du dépôt » | `alexsahut` |
| « Nom du dépôt » | `jeedom2ha` |
| « Token (facultatif) » | laisser vide |
| « Branche » | `stable` |

3. Cliquez sur **« Sauvegarder »** : Jeedom télécharge et installe le plugin, puis affiche seulement **« Sauvegarde réussie »**. Le plugin est alors installé, mais pas encore actif.
4. Rechargez la page **Gestion des plugins** : jeedom2ha y apparaît. S'il n'y est pas, le téléchargement a sans doute échoué : ouvrez le journal `update`.

> **Le champ « Branche » propose `master` par défaut : remplacez-le par `stable`.** Ce dépôt n'a pas de branche `master`.

**L'avertissement rouge en haut de la fenêtre** est celui que Jeedom affiche pour tout plugin installé hors du Market ; il ne signale pas une erreur. Il a une vraie conséquence : l'équipe Jeedom n'aide pas pour ce plugin, et elle annonce aussi la « perte globale d'assistance » de sa part, donc pas seulement pour jeedom2ha. Si vous comptez sur l'assistance de Jeedom, décidez en connaissance de cause avant de continuer. Pour jeedom2ha, l'aide se demande sur la page [Issues](https://github.com/alexsahut/jeedom2ha/issues) du projet.

### 3. Activer le plugin

Dans Jeedom : **Plugins → Gestion des plugins → jeedom2ha → Activer**.

### 4. Installer les dépendances

L'activation lance d'elle-même l'installation des dépendances : comptez quelques minutes. Suivez-la dans le journal `jeedom2ha_packages`, jusqu'à la ligne « End of package installation ». Ne cliquez sur **« Relancer »** de la zone « Dépendances » que si leur état reste « NOK » une fois l'installation terminée : un second lancement pendant l'installation est refusé (« une installation est déjà en cours »).

Pendant cette installation, Jeedom peut tenter de démarrer le démon trop tôt : le journal `jeedom2ha` affiche alors « Failed to start daemon within 20s », et le journal `jeedom2ha_daemon` « No module named 'jeedomdaemon' ». C'est sans conséquence : le démon démarre normalement dès que les dépendances sont installées.

### 5. Configurer le broker MQTT

Saisissez l'hôte et le port du broker (si le broker tourne sur la machine Jeedom, l'hôte est `127.0.0.1`), puis cliquez sur « Tester, enregistrer et redémarrer le démon ». Tous les champs sont décrits dans [Configuration](index.md#configuration) ; le pas-à-pas complet est dans [Premiers pas](premiers-pas.md).

### 6. Vérifier le démon

- Sur la page du plugin, le démon doit être **« OK »**.
- Le statut du pont `jeedom2ha/bridge/status` doit être publié sur le broker. La barre d'état de la page du plugin doit alors afficher « Démon » : « Actif » et « MQTT » : « Connecté ».

---

## Contrôle de réussite

L'installation est réussie lorsque la page du plugin dans Jeedom **liste les équipements découverts** et propose le bouton **« Relire Jeedom »**. Dans Home Assistant, ouvrez ensuite **Paramètres › Appareils et services › MQTT** pour retrouver vos équipements (voir [Première publication](index.md#première-publication--le-guide-de-démarrage)).

Sur un Jeedom neuf, la liste est vide : [créez d'abord un équipement](premiers-pas.md#votre-jeedom-est-vide-).

### Quelle version est installée ?

Pour un plugin installé depuis GitHub, Jeedom affiche comme version une longue suite de lettres et de chiffres (le *commit*), pas le numéro de version. Le numéro, par exemple 1.3.0, se lit à deux endroits :

- **dans Home Assistant**, une fois le plugin connecté : **Paramètres › Appareils et services › MQTT**, appareil **« Jeedom (jeedom2ha) »**, version du micrologiciel (*firmware*) ;
- **dans Jeedom**, sur la page du plugin : menu **« ⋯ » › « Vérifier l'installation… »**, partie **« Pour le support »** ; le numéro est dans le fichier de diagnostic téléchargé, sous `versions`, ligne `plugin`.

---

## Mise à jour et retour arrière

> La mise à jour a été essayée sur un Jeedom 4.6.2 neuf. Le retour arrière, lui, n'a pas été testé sur une installation réelle.

**Avant toute mise à jour**, faites une sauvegarde de Jeedom (**Réglages → Système → Sauvegardes**). Vous pouvez aussi garder une copie du dossier du plugin, **en dehors de `/var/www/html/plugins/`** pour que Jeedom ne la prenne pas pour un plugin :

```bash
sudo cp -a /var/www/html/plugins/jeedom2ha ~/jeedom2ha.sauvegarde
```

**Mise à jour** : ouvrez **Réglages → Système → Centre de mise à jour** et cliquez sur **« Vérifier les mises à jour »**. Quand la branche `stable` a changé, la ligne jeedom2ha propose **« Mettre à jour »**. Relancez ensuite les dépendances si Jeedom le demande, puis vérifiez que le démon est « OK ».

> **Après une mise à jour ou une réactivation du plugin, le démon est arrêté.** Jeedom ne le relance qu'à son contrôle, toutes les 5 minutes : attendez jusqu'à 5 minutes, ou démarrez-le vous-même dans la zone « Démon » de la page de configuration du plugin. Pendant ce temps, vos équipements sont indisponibles dans Home Assistant.

**Retour arrière** : Jeedom ne propose pas de revenir à la version précédente depuis cette page. Deux possibilités :

- restaurer la sauvegarde de Jeedom : tout Jeedom revient alors à la date de la sauvegarde, pas seulement le plugin ;
- remettre la copie du dossier à la place de `plugins/jeedom2ha`, puis redémarrer le démon :

```bash
sudo mv /var/www/html/plugins/jeedom2ha ~/jeedom2ha.remplace
sudo cp -a ~/jeedom2ha.sauvegarde /var/www/html/plugins/jeedom2ha
sudo chown -R www-data:www-data /var/www/html/plugins/jeedom2ha
```

Après un retour par copie du dossier, **« Réinstaller »** dans le Centre de mise à jour remettrait la version récente.

---

## Méthode de secours : l'archive ZIP

À utiliser seulement si la source Github n'est pas utilisable. **Jeedom ne propose alors pas les mises à jour du plugin** : c'est à vous de refaire l'opération. Il faut un accès en ligne de commande à la machine Jeedom, avec les droits d'administration (`sudo`).

Téléchargez l'archive de la branche `stable` : `https://github.com/alexsahut/jeedom2ha/archive/refs/heads/stable.zip`. Elle contient un dossier **`jeedom2ha-stable`**, à renommer en **`jeedom2ha`** : Jeedom ne reconnaît le plugin que sous ce nom.

```bash
unzip stable.zip
sudo mv jeedom2ha-stable /var/www/html/plugins/jeedom2ha
sudo chown -R www-data:www-data /var/www/html/plugins/jeedom2ha
```

Reprenez ensuite à l'étape [Activer le plugin](#3-activer-le-plugin).

**Pour mettre à jour par archive**, sauvegardez comme ci-dessus, puis copiez le contenu **par-dessus** le dossier existant (un `mv` imbriquerait le nouveau dossier dans l'ancien) et redémarrez le démon :

```bash
unzip stable.zip
sudo cp -a jeedom2ha-stable/. /var/www/html/plugins/jeedom2ha/
sudo chown -R www-data:www-data /var/www/html/plugins/jeedom2ha
```

### Passer d'une archive ZIP à la source Github

> Déduit du code de Jeedom 4.5 et 4.6, non testé sur une installation réelle. Faites une sauvegarde avant.

Ne supprimez pas le plugin : suivez les étapes [1](#1-activer-la-source-github-dans-jeedom) et [2](#2-ajouter-le-plugin) ci-dessus avec le même ID logique `jeedom2ha`. Jeedom rattache alors le plugin déjà présent à la source Github et installe la branche `stable` par-dessus. Les fichiers qui n'existent plus dans la nouvelle version peuvent rester en place.

Si le téléchargement échoue, la fenêtre peut quand même afficher « Sauvegarde réussie » : vérifiez le journal `update` et la ligne jeedom2ha du Centre de mise à jour.

---

## Désinstaller

Suivez cet ordre : le plugin ne retire rien de Home Assistant quand vous le désinstallez.

1. **Retirez d'abord tout de Home Assistant.** Le plugin et son démon doivent être actifs, et MQTT connecté. Sur la page du plugin, ouvrez le menu **« ⋯ »**, choisissez **« Supprimer tout de Home Assistant… »**, puis confirmez. Les équipements et les scénarios publiés sont retirés. Leur historique, les tableaux de bord et les automatisations qui les utilisent seront touchés.
   Si vous avez coché **« Publier la santé de Jeedom »**, décochez aussi cette case dans la configuration du plugin et enregistrez : l'action précédente ne retire pas l'appareil « Santé de Jeedom ».
2. **Désinstallez ensuite le plugin** dans Jeedom, depuis **Plugins → Gestion des plugins → jeedom2ha**. **Ne cliquez pas sur « Appliquer (n) »**, que la page du plugin propose après l'étape 1 : tout serait publié de nouveau. Jeedom ne rappelle pas l'étape 1 au moment de désinstaller.
3. **Supprimez enfin l'appareil du pont**, qui reste dans Home Assistant : ouvrez **Paramètres › Appareils et services › MQTT**, puis supprimez l'appareil **« Jeedom (jeedom2ha) »**.

> **Sans l'étape 1**, les entités restent dans Home Assistant, indisponibles. **Désactiver le plugin ne suffit pas** : une simple désactivation ne supprime rien dans Home Assistant.

Après une désinstallation complète, il reste des messages conservés sur le broker (`jeedom2ha/<id>/state` et `jeedom2ha/<id>/availability`) et les journaux du plugin dans Jeedom, sans conséquence dans Home Assistant.

---

## Ce qui n'est pas nécessaire

- **Docker** : il sert uniquement d'outil de démonstration pour le développement. Il n'est pas requis pour une installation réelle.
- **Le plugin Virtuel** : il n'est utilisé que par l'environnement de démonstration. Une installation réelle n'en a pas besoin.

---

## Un problème ?

Consultez la section [Dépannage](index.md#dépannage) du guide, ou ouvrez un ticket sur la page [Issues](https://github.com/alexsahut/jeedom2ha/issues) du projet, en joignant si possible un extrait du journal `jeedom2ha`.
