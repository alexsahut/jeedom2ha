# Changelog — jeedom2ha (beta)

>**NOTE**
>
>S'il n'y a pas d'information sur la mise à jour, c'est que celle-ci concerne uniquement de la documentation, une traduction ou des corrections mineures.

---

# 2026-12-29 — Connexion au broker : « Vérifier le certificat » est cochée par défaut

- Nouvelle installation : la case « Vérifier le certificat » est affichée cochée, comme le plugin l'applique. Avant, elle s'affichait décochée, et le premier enregistrement désactivait la vérification sans le dire. « Réinitialiser le formulaire » la recoche aussi.
- **Si vous utilisez TLS, vérifiez cette case** dans la configuration du plugin : elle a pu être décochée à votre insu. Le plugin ne peut pas le savoir et ne change donc pas votre réglage. Laissez-la décochée si le certificat du broker est auto-signé.

---

# 2026-12-29 — Premier démarrage : le guide s'ouvre vraiment tout seul

- Sur un Jeedom sans équipement, ou dont aucun équipement n'est encore publié, le guide de démarrage s'ouvre maintenant de lui-même. Son étape 4 n'est plus « Fait » tant que rien n'est publié.
- Il ne s'ouvre pas si vous avez exclu tous vos équipements, ni pendant la première relecture qui suit le démarrage du démon.
- Sans équipement, la barre d'état dit « Aucun équipement dans Jeedom » au lieu de « Rien à faire ».

---

# 2026-12-29 — Configuration : le démon redémarre vraiment, ou l'écran le dit

- « Démon redémarré » n'est coché que si le démon a vraiment redémarré et répond. Avant, la coche pouvait s'allumer alors que Jeedom avait refusé de le relancer.
- Jeedom impose 45 secondes entre deux démarrages du démon : la page attend, avec un compte à rebours, avant d'arrêter un démon qui tourne.
- Premier réglage : si le démon est arrêté, le bouton le démarre lui-même, puis teste et enregistre.
- Messages plus justes : « Le démon est arrêté » au lieu d'un délai dépassé ; « Aucun broker MQTT détecté » disparaît une fois les réglages enregistrés ; l'aide de l'hôte indique `127.0.0.1` pour un broker installé sur la machine Jeedom.

---

# 2026-12-24 — Volets : seuls les boutons qui fonctionnent sont proposés

- Home Assistant ne propose plus « Ouvrir », « Fermer » ou « Arrêter » pour un volet qui n'a pas la commande correspondante (l'ordre était refusé) ; un brise-soleil orientable (BSO) s'ouvre et se ferme maintenant avec ses propres boutons. Portails et portes motorisées : inchangés.

---

# 2026-12-22 — Portails et portes motorisées en mode bascule : « Ouvrir » et « Fermer » comme dans Homebridge

- Pour un portail ou une porte motorisée piloté par une **bascule**, « Ouvrir » et « Fermer » envoient maintenant la bascule **même quand l'état est « arrêté » (253) ou inconnu** : la logique Jeedom (scénario ou virtuel) décide du mouvement, comme avec Homebridge. Avant, le plugin refusait ces ordres à sa place.
- Le plugin ne refuse plus que l'ordre qui vise la position **déjà atteinte** ou **déjà en cours d'atteinte** (par exemple « Ouvrir » sur un portail ouvert ou en ouverture). Un ordre dans le sens contraire d'un mouvement est transmis : la logique Jeedom décide (arrêt ou inversion selon l'installation).
- Le démon écrit une ligne d'avertissement quand il transmet un ordre depuis un état arrêté ou inconnu, et une autre si le portail part ensuite dans le sens contraire de la demande. Il n'envoie jamais de seconde bascule de lui-même, et le verrou de 60 secondes contre les doubles appuis reste en place.
- Inchangés : les portails à boutons d'ouverture et de fermeture directs, l'absence de bouton Stop, la configuration publiée et le capteur « État ».

---

# 2026-11-23 — Alarmes : état affiché et armement par mode

- L'état de l'alarme Jeedom remonte dans Home Assistant : désarmée, armée (présent, absent ou nuit), en attente, déclenchée. S'il ne peut pas être lu, il est affiché « inconnu ».
- « Armer (présent) », « Armer (absent) » et « Armer (nuit) » lancent le mode associé dans le plugin Homebridge. Si ce mode est déjà le mode courant de l'alarme désarmée, l'alarme est bien armée.
- Aucun armement n'est accepté quand l'alarme est déclenchée ou en délai d'entrée.
- Nouveau **code de désarmement**, facultatif, dans la configuration. À savoir : Home Assistant envoie le code saisi en clair sur le broker MQTT au moment du désarmement. Protégez le broker comme indiqué dans la section [Alarmes](index.md#alarmes).

# 2026-11-23 — Bascule d'un scénario : mise à jour légère

- Quand seule l'activation d'un ou plusieurs scénarios change (par exemple un scénario qui en active et désactive un autre), la tâche périodique ne relance plus une synchronisation complète : elle met seulement à jour la disponibilité des boutons publiés concernés dans Home Assistant, et l'état « Actif / Inactif » de l'écran des scénarios. Le résultat est le même qu'avec une synchronisation complète. Dans tout autre cas, ou en cas de doute, la synchronisation complète a lieu comme avant.

# 2026-11-19 — Santé de Jeedom dans Home Assistant (option)

- Nouvelle case **« Publier la santé de Jeedom »** dans la configuration, **décochée par défaut** : elle publie un appareil « Santé de Jeedom », en lecture seule, avec l'état du démon de chaque plugin qui en a un, les nombres de démons en service et arrêtés (un état illisible compte comme arrêté), le nombre de mises à jour disponibles, le nombre de messages (jamais leur texte) et la version du cœur.
- Relevé toutes les 5 minutes, envoyé seulement s'il change. Décocher la case retire l'appareil de Home Assistant. Case décochée, rien ne change dans ce qui est publié.

---

# 2026-11-16 — Portails et portes motorisées : capteur « État »

- Un portail ou une porte motorisée publié comme **ouvrant** (types génériques de portail ou de porte motorisée, avec un état numérique) gagne un capteur **« État »** sur le même appareil : il affiche les cinq états de la convention barrière (`closed`, `closing`, `stopped`, `opening`, `open`), dont l'état **arrêté** que Home Assistant ne sait pas afficher pour un ouvrant. Une valeur hors de la table n'est pas publiée.
- Le capteur est en lecture seule et suit l'ouvrant : pas de capteur si l'ouvrant est exclu, non publié ou retypé. L'ouvrant, son identifiant, sa découverte et ses ordres ne changent pas.

---

# 2026-11-15 — Modes publiés en liste de choix

- Un **mode** Jeedom (une info texte posée par plusieurs actions qui écrivent chacune une valeur fixe, par exemple `manu`, `auto` ou `Absence` pour un chauffe-eau virtuel) est publié dans Home Assistant comme une **liste de choix** (`select`) : les choix sont les valeurs exactes, l'état suit l'info (une valeur inconnue donne un état inconnu), et choisir une option exécute l'action qui l'écrit.
- Reconnu par les types « Mode » du cœur (`MODE_STATE` / `MODE_SET_STATE`), par une action « Liste » reliée à l'info, ou par les actions reliées à l'info. Quand un seul côté est reconnu, « Corriger le type » complète l'autre : **« Mode (état) »** sur l'info, **« Mode (commande) »** sur une action, sans jamais modifier les types génériques de Jeedom.
- La liste **s'ajoute** aux entités de l'équipement : aucune entité, aucun identifiant ni aucun topic existant ne change.

---

# 2026-11-15 — Interrupteur : la bonne paire On / Off

- Un équipement qui porte **plusieurs ordres On et Off** (par exemple un chauffe-eau virtuel dont une paire pilote le relais et une autre change un mode) : l'interrupteur de Home Assistant utilise maintenant la paire **reliée à l'état** de l'appareil, au lieu de la dernière lue. Le lien se lit dans Jeedom : pour un virtuel, « Commande information à mettre à jour » de l'action (ou l'info qu'elle écrit) ; pour un autre plugin, la commande d'état liée de l'action.
- Si aucune paire n'est reliée de façon sûre, le plugin ne devine pas : pas d'interrupteur, et la cause « plusieurs ordres On/Off — reliez à l’état, dans Jeedom, ceux qui pilotent l’appareil » s'affiche (bande « Ordres On/Off en double »). Les autres entités de l'équipement restent publiées.
- Un équipement à une seule paire On / Off ne change pas. Les types génériques de Jeedom ne sont jamais modifiés.

---

# 2026-11-14 — Refonte de l'interface (front v3)

- **Plus de phrases à l'écran.** Un état se lit à sa couleur, son icône et son mot ; l'explication est dans l'info-bulle, et « En savoir plus » mène à la documentation, réécrite écran par écran.
- **Barre d'état sur une ligne** : pastilles Démon, MQTT et Home Assistant, « Relu HH:MM », ✓ « Rien à faire » seulement après une relecture réussie de moins de 24 h (sinon « Non vérifié »), bouton « Appliquer (n) » quand des réglages attendent, ⚙ pour la configuration, menu « ⋯ » pour le reste.
- **Page maison** : le chiffre « publiés sur le total », des puces qui filtrent les pièces, une seule liste « À faire », des tuiles de pièce compactes.
- **Pièce et fiche** : un arbre de toute la maison avec recherche, un fil d'Ariane cliquable, une cause en une ligne avec le bouton qui corrige.
- **« Corriger le type »** s'ouvre par-dessus la page ; **« Choisir ce qui est publié »** n'a plus qu'une entrée, avec des cases à trois états ; la configuration ne garde que le broker.
- **Scénarios au choix**, dans un nouvel onglet « Scénarios » : les scénarios déjà publiés le restent, rien ne disparaît de Home Assistant ; un scénario créé ensuite arrive **non publié**, marqué ✱, et se publie d'un interrupteur, puis « Appliquer ». Sur une installation neuve, aucun scénario n'est publié avant votre choix.
- Le guide de démarrage ne dit « Fait » que pour ce qu'il a constaté, et ne revient plus une fois terminé.
- Les équipements publiés et leurs identifiants dans Home Assistant ne changent pas.

---

# 2026-11-14 — Vue de travail : un seul arbre, une fiche plus courte

- L'arbre de la vue de travail contient toujours toute la maison ; une carte l'ouvre sur sa pièce. La bascule « Cette pièce | Toute la maison » disparaît ; la recherche filtre tout l'arbre et le volet de droite dit « n résultats ».
- Le fil d'Ariane `Maison › Niveau › Pièce` est cliquable et remplace les boutons « Page principale » et « Pièces ». Dans l'arbre, l'état d'un équipement se lit à son icône (le mot en info-bulle).
- Fiche d'un équipement : en-tête sur deux lignes (le menu « ⋯ » à droite), une bande d'une ligne par cause avec « Publier en <type> ▾ », un bloc « Dans Home Assistant » d'une ligne par entité (identifiant à copier). « Toujours » n'est plus grisé sur un équipement publié. Aucune requête de plus, aucune publication changée.

---

# 2026-11-13 — Thermostats : la carte de Home Assistant devient utilisable

- Un thermostat Jeedom (plugin « Thermostat », ou tout équipement portant les mêmes types génériques) montre dans Home Assistant la température mesurée, la consigne, le mode (chauffe ou arrêt), le preset en cours et si le chauffage chauffe. Avant, il apparaissait éteint, sans température ni consigne.
- La consigne se règle depuis Home Assistant (pas de 0,5, bornes du thermostat ; une valeur hors bornes est refusée). L'arrêt et la reprise de la chauffe, ainsi que chaque mode du thermostat (en preset, sous son nom exact), sont pilotables. L'arrêt est reconnu par l'identifiant de l'ordre d'arrêt, jamais par son nom.
- Le verrouillage du thermostat devient un interrupteur « Verrouillage » sur le même appareil. Un thermostat verrouillé ignore tous les ordres.
- L'identifiant du thermostat ne change pas (`climate.jeedom2ha_<équipement>`) ; l'interrupteur de verrouillage est une nouvelle entité. La température extérieure n'est pas reprise. Détail dans la section « Thermostats » de la documentation.

---

# 2026-11-12 — Scénarios : des boutons qui ne disparaissent plus

- Un scénario Jeedom désactivé garde son bouton dans Home Assistant : le bouton est **grisé** (indisponible) et un appui est refusé sans rien lancer dans Jeedom. Avant, le bouton disparaissait et revenait au gré des activations, ce qui cassait les automatisations et tableaux de bord qui le citaient. Seul un scénario supprimé de Jeedom perd son bouton.
- Le plugin réévalue toutes les 5 minutes, sans redémarrage ni « Relire Jeedom », l'état actif ou désactivé des scénarios et des équipements et les exclusions ; il ne relit Jeedom que si quelque chose a changé. La raison affichée pour un équipement non publié suit ainsi l'état réel (par exemple « désactivé » au lieu d'une raison périmée). Comme « Relire Jeedom », cette réévaluation applique aussi les réglages en attente. La tâche (`cron5`) se désactive dans la page du plugin.
- L'export de décision indique l'origine de la synchro (`sync_origin` : démarrage, relecture ou réévaluation).

---

# 2026-11-12 — Serrures : des serrures dans Home Assistant

- Une serrure Jeedom (types `LOCK_STATE`, `LOCK_CLOSE`, `LOCK_OPEN` : état, verrouiller, déverrouiller) est publiée comme une serrure (`lock`) avec son état réel (verrouillé, déverrouillé, bloqué), lu comme le fait le plugin Homebridge. Il faut un état et au moins une des deux actions ; sans action `LOCK_OPEN`, aucun déverrouillage n'est jamais envoyé.
- Le plugin ne règle pas l'exposition à Assist : déverrouiller à la voix reste un choix à faire dans Home Assistant.
- **Changement d'identifiant** : le capteur binaire de classe « serrure » (ou un bouton sur une action de la serrure) est retiré et remplacé par `lock.jeedom2ha_<équipement>_<commande d'état>`. Pensez à reprendre les automatisations qui l'utilisaient. Détail dans la section « Serrures » de la documentation.

---

# 2026-11-11 — Vannes d'arrosage : des vannes dans Home Assistant

- Une vanne d'arrosage, un robinet ou une vanne générique Jeedom (types Homebridge `IRRIG_*`, `FAUCET_*`, `VALVE_*` : état, ouvrir, fermer) est publié comme une vanne (`valve`) avec son état réel, pilotable par Assist. Un programmateur à plusieurs zones donne une vanne par zone.
- Sans trio complet (état, ouverture et fermeture), rien ne change. Avec plusieurs zones, chaque action doit désigner l'état de sa zone (champ « Valeur » de l'action dans Jeedom), sinon aucune vanne n'est publiée.
- **Changement d'identifiant possible** : une entité qui utilisait une commande du trio (par exemple un bouton sur l'action d'ouverture) est retirée et remplacée par la vanne (`valve.jeedom2ha_<équipement>_<commande d'état>`). Les autres entités de l'équipement restent les mêmes. Pas de position, de minuterie ni de programme d'arrosage. Détail dans la section « Vannes d'arrosage » de la documentation.

---

# 2026-11-01 — Portails et portes motorisées : des ouvrants dans Home Assistant

- Un portail ou une porte motorisée Jeedom (types `GB_TOGGLE`, ou `GB_OPEN` et `GB_CLOSE`, avec un état numérique `BARRIER_STATE` ou `GARAGE_STATE`) est publié comme un ouvrant (`cover`, classe portail `gate` ou porte de stationnement) avec son état réel (ouvert, fermé, en ouverture, en fermeture), au lieu d'un simple bouton. Il devient pilotable par Assist.
- La bascule n'est envoyée que depuis la position fermée (pour ouvrir) ou ouverte (pour fermer), après une relecture de l'état dans Jeedom ; elle est refusée pendant un mouvement, quand le portail est arrêté, et après une bascule déjà envoyée tant que le mouvement attendu n'est pas signalé (au-delà de 60 secondes sans mouvement, jusqu'à un changement d'état ou un redémarrage du démon). Les ordres « retenus » par le broker ne sont jamais exécutés.
- **Changement d'identifiant** : le bouton `button.jeedom2ha_<id>` est retiré et remplacé par `cover.jeedom2ha_<id>`. Pensez à reprendre les automatisations qui utilisaient le bouton. Détail dans la section « Portails » de la documentation (ce que le plugin publie).

---

# 2026-11-01 — Le pont apparaît sous son nom dans Home Assistant

- Home Assistant affiche désormais vos appareils « Connectés via Jeedom (jeedom2ha) » au lieu de l'adresse du broker MQTT. L'appareil « Jeedom (jeedom2ha) » porte une entité « État du pont » (« Connecté » / « Déconnecté ») qui suit le démon.
- Aucun appareil ni aucune entité existants ne changent d'identifiant ; le pont n'entre dans aucun compteur ni dans l'export de décision.

---

# 2026-10-21 — Jeedom 4.5 minimum

- Le plugin exige désormais **Jeedom 4.5 ou supérieur** (Debian 12). Jeedom 4.4 n'est pas prévu pour Debian 12, et le démon du plugin s'appuie sur l'environnement Python isolé géré par le cœur, absent des premières versions 4.4.

---

# 2026-10-20 — Export de décision : ce que le plugin a décidé, dans un fichier

- Le menu « ⋯ » de la page principale propose « Télécharger l'export de décision… » : un fichier JSON qui dit, pour chaque équipement, chaque commande et chaque scénario, ce que le plugin a décidé (publié ou non, et pourquoi), d'après la dernière synchronisation ou le dernier « Publier ».
- Le fichier ne contient que des identifiants : aucun nom d'équipement, de pièce, de commande ni de scénario, aucun secret. Il est réservé à l'administrateur.
- Lecture seule : rien de ce qui est publié dans Home Assistant ne change.

---

# 2026-10-19 — Exclure une pièce depuis la surface ; configuration : plugins à cocher

- Une pièce entière s'exclut (et ne s'exclut plus) **depuis sa carte** (menu « ⋯ ») ou **depuis le détail de la pièce**. La confirmation annonce combien d'entités vont quitter Home Assistant (« 5 entités seront retirées de Home Assistant. »), puis le plugin enregistre l'exclusion et relit Jeedom aussitôt, sans état « À appliquer ». La carte affiche « Pièce exclue ». La pièce prime sur « Toujours » ; « Sans pièce » ne s'exclut pas ; les sous-pièces ne sont pas exclues avec leur parent.
- Dans la configuration du plugin, « Plugins exclus » devient une **liste à cocher** des plugins présents dans Jeedom (même réglage, même format, rien n'est perdu : un plugin exclu mais absent de Jeedom reste coché « (absent de Jeedom) »). Le champ de saisie « Pièces exclues » disparaît au profit d'un renvoi vers la page du plugin ; les pièces déjà exclues sont reprises telles quelles.
- La route agrégée du démon ajoute `present_in_ha` à chaque entité (un seul champ, aucune décision modifiée) pour que le nombre d'entités annoncé soit exact. Aucune autre modification du démon.

---

# 2026-10-19 — Cause d'exclusion affichée

- Un équipement « Exclu » dit maintenant **pourquoi** : « par le plugin X », « par la pièce » ou « individuelle », sur sa ligne dans l'arbre de la vue de travail ; sa phrase complète et l'endroit où agir sont dans son détail, avec un bouton qui ouvre la configuration du plugin.
- Le détail d'une pièce ajoute une ligne « Exclus : » (par exemple « 2 par le plugin X, 1 individuelle »), et la carte de la pièce un repère gris « N exclus » dont l'infobulle donne la même ventilation.
- Ce n'est pas un état de plus, et un équipement désactivé n'affiche jamais de cause d'exclusion. Le nom du plugin est lu par la page dans Jeedom.
- Aucune modification du démon, ni de ce qui est publié dans Home Assistant. Aucune requête de plus.

---

# 2026-10-19 — Vue de travail : une carte ouvre la pièce seule

- Un clic sur une carte de pièce ouvre la vue de travail sur **cette pièce seule** : elle est tout de suite visible, même dans une maison de plus de vingt pièces. Le bouton « Toutes les pièces », en tête de l'arbre, élargit à toute la maison en gardant votre choix.
- Depuis une puce, un segment de la jauge ou une ligne de la liste filtrée, la vue s'ouvre sur toutes les pièces, comme avant.
- Le bouton qui ramène à la page principale s'appelle désormais « Page principale ». L'adresse de la page garde la portée (`seule:1`) ; « Précédent » garde ses trois niveaux.
- Aucune modification du démon, ni de ce qui est publié dans Home Assistant. Aucune requête de plus.

---

# 2026-10-19 — Vue de travail : l'arbre des pièces et le détail, sans fenêtre

- Un clic sur une carte de pièce, sur une puce ou un segment de la jauge, ou sur une ligne de la liste filtrée ouvre une **vue de travail** dans la page du plugin, à la place de l'ancienne fenêtre de pièce : l'arbre des pièces et de leurs équipements à gauche (recherche, filtres), le détail à droite.
- Le détail d'une pièce propose « Republier la pièce », le menu « ⋯ » et la liste « À traiter dans cette pièce » (équipements bloqués ou à appliquer, cause dite une fois, « Ouvrir les types génériques » ou « Appliquer »). Le détail d'un équipement reprend l'état, le réglage de publication, le tableau des commandes et les actions déjà connus.
- La configuration d'un équipement n'est lue que lorsque vous le choisissez ; ouvrir une pièce ne lit plus que les chiffres déjà chargés par la page principale.
- « Toutes les pièces » et le bouton « Précédent » du navigateur reviennent à la page principale telle que vous l'avez laissée ; l'adresse de la page garde la sélection.
- Sur tablette, l'arbre devient un tiroir « Pièces » sous une largeur d'écran de 980 pixels ; la vue s'adapte à la rotation.
- Aucune modification du démon, ni de ce qui est publié dans Home Assistant.

---

# 2026-10-19 — Page principale : barre de santé compacte, jauge de la maison et cartes de pièce

- Le bandeau bleu disparaît : une ligne d'aide discrète avec un lien « Aide » le remplace.
- La barre de santé tient sur une ligne et porte les actions : « Republier tout », « Relire Jeedom » et un menu « ⋯ » qui range « Télécharger le diagnostic… » et, en rouge, « Supprimer tout de Home Assistant… ».
- Un bloc « publiés sur » le total donne dès le premier écran l'état de la maison, avec une jauge dont chaque segment filtre la liste des équipements, toutes pièces confondues. « Actualiser » relit les chiffres ; ils sont aussi relus après chaque action et au retour sur l'onglet.
- Les cartes de pièce montrent leur propre jauge et leurs repères (bloqués, à appliquer, non lus), l'icône et la couleur choisies dans Jeedom, et sont regroupées par objet parent.
- Aucune modification du démon, ni de ce qui est publié dans Home Assistant.

---

# 2026-10-18 — Un seul état par équipement, mots unifiés et fenêtre de pièce réorganisée

- Chaque équipement porte **un seul état**, dit avec le même mot et la même couleur dans le badge, la ligne de son panneau et les compteurs de la pièce : Publié, À appliquer, Bloqué, Exclu, Désactivé ou Rien à publier (« Désactivé » l'emporte sur « Exclu »). L'ancien état « partiel » devient la mention orange « N bloquées » à côté de « Publié ». Voir la page « Les états et les compteurs ».
- Le réglage de publication est un contrôle à trois positions : **Automatique, Toujours, Jamais** (il remplace « Exclure », « Forcer » et « Revenir au mode automatique »). « Appliquer » n'apparaît que lorsqu'un réglage attend ; « Republier » et « Supprimer de Home Assistant… » passent dans un menu « ⋯ ».
- Le tableau des commandes est regroupé par entité (colonnes : Commande, Dans Home Assistant, Type Jeedom, Type HA). La cause d'un blocage est dite une seule fois, avec un bouton « Ouvrir les types génériques ». Les commandes sans équivalent dans Home Assistant sont repliées sous le tableau et ne comptent plus comme des défauts.
- Un seul équipement est déplié à la fois, son en-tête reste visible, et la fenêtre n'a plus qu'une barre de défilement.
- Les couleurs suivent les thèmes clair et sombre de Jeedom.
- Les mots de l'interface changent : « Bridge » devient « Démon », « Rescanner la topologie Jeedom » devient « Relire Jeedom », « Override HA » devient « Type HA ». Aucune modification du démon, ni de ce qui est publié dans Home Assistant.

---

# 2026-10-18 — Debian 12 seulement

- Le plugin est désormais annoncé pour Debian 12 seulement (Debian 11 est en fin de vie).

---

# 2026-10-18 — Licence AGPL-3.0-or-later

- À partir de la version 1.2.0, le plugin est publié sous AGPL-3.0-or-later. Les versions
  antérieures restent publiées sous leur licence d'origine.

---

# 2026-10-12 — Plus de nom doublé dans Home Assistant

- Quand une entité porte exactement le nom de son appareil (boutons de scénario, équipements à une entité), Home Assistant affichait le nom deux fois (« X X »). Le nom n'est plus doublé et l'assistant vocal retrouve l'entité sous son nom. Seul le nom affiché change : aucun identifiant d'entité n'est modifié.

---

# 2026-10-12 — Compteurs fondés sur la présence dans Home Assistant et actions plus lisibles

- Les compteurs d'une pièce disent maintenant ce qui est **réellement dans Home Assistant** : équipements et commandes publiés, en attente d'application, non pris en charge (les équipements exclus ou désactivés restent comptés à part). Un équipement déplié affiche aussi ses propres compteurs. Voir la page « Les compteurs »
- Les boutons disent leur portée : « Exclure l’équipement » / « Exclure cette entité » (idem pour « Forcer » et « Revenir au mode automatique »). Sur un équipement qui n'a qu'une seule entité, les boutons d'entité qui faisaient la même chose que ceux de l'équipement ne sont plus affichés
- « Supprimer puis recréer » devient « Supprimer de Home Assistant » (équipement, pièce, parc) : l'action supprime seulement, elle ne recrée rien ; la confirmation rappelle que « Republier » remet l'équipement. Le comportement n'a pas changé
- Le sélecteur « Override HA » est désactivé, avec une explication, sur une commande portée par plusieurs entités (le type choisi ne s'appliquerait qu'à l'entité principale de l'équipement)
- La liste « Override HA » ne propose plus que les types qui peuvent aboutir pour la commande : un type que Home Assistant refuserait toujours (même avec « Forcer ») n'est plus proposé, et le sélecteur est grisé, avec une explication, quand aucun type ne reste (la voie normale est alors de préciser les types génériques dans Jeedom)
- Le bandeau de santé est relu aussi quand « Republier » (ou une action de pièce) échoue
- Rien de ce qui est publié dans Home Assistant ne change : mêmes topics, mêmes `unique_id`, mêmes payloads

---

# 2026-10-12 — Noms Jeedom dans Home Assistant et entity_id stable

- Chaque appareil prend le nom de l'équipement Jeedom, identique pour toutes ses entités (avant, un appareil pouvait porter le nom d'une de ses commandes). Un équipement à une seule entité affiche le nom de l'équipement ; pour un équipement à plusieurs entités, l'entité principale (lumière, interrupteur, volet…) porte le nom de l'équipement et s'affiche sous le nom de l'appareil, tandis que les autres entités portent le nom de leur commande, affiché à la suite du nom de l'appareil
- Un renommage dans Jeedom atteint Home Assistant au prochain rescan, redémarrage du démon ou « Republier »
- Les entités nouvelles ou recréées reçoivent un `entity_id` technique stable (`<domaine>.jeedom2ha_…`) : une entité supprimée puis recréée reprend son `entity_id` technique, et les automatisations, scripts et cartes qui le citent survivent à la recréation
- Les `entity_id` déjà présents dans Home Assistant ne changent pas. Les noms affichés des appareils et entités non personnalisés sont mis à jour au prochain rescan ; les noms et pièces que vous avez choisis à la main dans Home Assistant sont conservés

---

# 2026-10-11 — Affichage d'une commande publiée par une entité secondaire

- Une commande d'état portée à la fois par une entité principale refusée et par une entité secondaire déjà publiée (par exemple un capteur binaire) s'affiche désormais « Sera publié : binary_sensor » et est comptée « prête » dans la synthèse de l'équipement et les compteurs de la pièce (auparavant « Ne sera pas publié » et « bloquante » à tort). Correction d'affichage uniquement : rien de ce qui est publié dans Home Assistant ne change
- Cause « état sans ordre On/Off » reformulée pour un équipement dont l'état est la seule commande : rien à piloter ; choisir le type `binary_sensor` puis « Forcer »

---

# 2026-10-11 — Scénario désactivé : son bouton disparaît de Home Assistant

- Un scénario Jeedom désactivé n'a plus de bouton dans Home Assistant : il est retiré au prochain rescan ou redémarrage du démon, et revient avec le même identifiant à la réactivation
- Les boutons de scénarios déjà orphelins (désactivés ou supprimés avant cette version) sont retirés au premier rescan
- Le bouton d'un scénario ne reprend plus la disponibilité ni le type d'un équipement qui porterait le même numéro : il suit uniquement l'état du pont

---

# 2026-10-11 — Nouvelle interface par pièce et documentation réécrite

- Nouvelle page principale : un bandeau de santé (Bridge, MQTT, Dernière synchro, Dernière opération), la zone « Actions Home Assistant » et une carte par pièce (plus une carte « Sans pièce »)
- Configuration par pièce : la fenêtre d'une pièce liste ses équipements, dit pour chacun s'il sera publié dans Home Assistant et, sinon, pourquoi, avec les mots de l'écran
- Tableau des commandes à quatre colonnes (« Commande », « Type Jeedom », « Override HA », « Diagnostic ») : le type Home Assistant d'une commande se choisit directement, avec vérification instantanée
- Nouveaux boutons « Exclure », « Forcer » (avec aperçu avant écriture) et « Revenir au mode automatique », par équipement et par entité Home Assistant ; « Appliquer » pour publier un réglage en attente ; chaque bouton grisé explique pourquoi dans une infobulle
- « Republier » et « Supprimer puis recréer » disponibles pour le parc, une pièce ou un équipement, avec confirmation et mise en garde
- « Rescanner la topologie Jeedom » directement sur la page principale
- Compteurs en haut de la fenêtre d'une pièce
- Retrait de l'ancienne synthèse globale du parc, du bouton « Diagnostic » et de l'onglet de la fiche d'équipement : leur contenu vit désormais dans la configuration par pièce
- Documentation utilisateur réécrite pour décrire cet écran, avec la liste des causes de non-publication
